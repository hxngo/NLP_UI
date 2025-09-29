# main_langgraph_roles.py
import os
from typing import TypedDict, List, Literal, Dict, Any
from datetime import datetime
from pathlib import Path

# LangChain / LangGraph
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver

# Tools
from langchain.tools import StructuredTool
from duckduckgo_search import DDGS
from docx import Document


# =========================
# 0) 공용 상태 정의 (LangGraph State)
# =========================
class Message(TypedDict):
    role: Literal["system", "user", "assistant", "tool"]
    name: str  # speaker name
    content: str


class WorldState(TypedDict):
    topic: str
    members: List[str]             # ["TeamLead","Member1","Member2"]
    roles: Dict[str, str]          # {"Member1": "Frontend", ...}
    artifacts: Dict[str, str]      # {"docx": "/path/file.docx", "ui": "/path/index.html"}


class ConversationState(TypedDict):
    messages: List[Message]


class GraphState(TypedDict):
    world: WorldState
    conv: ConversationState
    step: str                      # "facilitate" | "member1" | "member2" | "scribe" | "done"
    turn: int


# =========================
# 1) LLM 준비
# =========================
def get_model():
    # 필요 시 model="gpt-4o" 등으로 교체 가능
    # 환경변수 OPENAI_API_KEY가 설정되어 있어야 합니다.
    return ChatOpenAI(model="gpt-4o-mini", temperature=0.3)


# =========================
# 2) Tools 구현
# =========================
def tool_web_search(query: str, k: int = 3) -> str:
    """
    간단 검색: DuckDuckGo. (서버 환경에 따라 User-Agent 차단될 수 있음)
    실서비스에선 캐싱/예외 처리/타임아웃/프록시 필수.
    """
    results = []
    try:
        with DDGS() as ddgs:
            for r in ddgs.text(query, max_results=k):
                results.append(f"- {r.get('title','')} :: {r.get('href','')}")
    except Exception as e:
        return f"검색 중 오류: {e!r}"
    return "검색 결과:\n" + "\n".join(results[:k]) if results else "검색 결과 없음"


def tool_make_docx(summary: str, outdir: str = "./artifacts") -> str:
    """
    중간 산출물: 역할 합의/한줄요약을 docx로 저장.
    """
    Path(outdir).mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = Path(outdir) / f"team_roles_{ts}.docx"
    doc = Document()
    doc.add_heading("Team Roles (Icebreaking Outcome)", level=1)
    doc.add_paragraph(summary)
    doc.add_paragraph(f"Created at: {datetime.now().isoformat()}")
    doc.save(path.as_posix())
    return path.as_posix()


def tool_make_ui(roles_json: Dict[str, str], outdir: str = "./artifacts") -> str:
    """
    간단 시각화: HTML/CSS로 역할 보드 생성. (정적 파일)
    """
    Path(outdir).mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = Path(outdir) / f"roles_board_{ts}.html"
    # 아주 단순한 스타일 (CDN 없이 인라인)
    css = """
    body { font-family: ui-sans-serif, system-ui, -apple-system, Segoe UI, Roboto; background: #f7fafc; padding: 24px; }
    .card { background: #fff; border: 1px solid #e2e8f0; border-radius: 16px; padding: 16px; margin-bottom: 12px; box-shadow: 0 1px 2px rgba(0,0,0,0.04); }
    .title { font-weight: 800; font-size: 20px; margin-bottom: 12px; }
    .role { display:flex; justify-content: space-between; padding: 8px 12px; border: 1px solid #e2e8f0; border-radius: 12px; margin-bottom: 8px; background: #f8fafc; }
    .muted { color: #64748b; font-size: 12px; }
    """
    rows = "\n".join(
        [f'<div class="role"><span>{name}</span><strong>{role}</strong></div>'
         for name, role in roles_json.items()]
    )
    html = f"""<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><title>Team Roles</title>
<style>{css}</style></head>
<body>
  <div class="card">
    <div class="title">팀 역할 보드</div>
    <div class="muted">아이스브레이킹을 통해 합의된 롤</div>
    {rows}
  </div>
  <div class="muted">Generated at {datetime.now().isoformat()}</div>
</body></html>"""
    path.write_text(html, encoding="utf-8")
    return path.as_posix()


WebSearchTool = StructuredTool.from_function(
    func=tool_web_search,
    name="web_search",
    description="간단 검색. query와 k(개수)를 받아 상위 결과를 요약 반환."
)

MakeDocxTool = StructuredTool.from_function(
    func=tool_make_docx,
    name="make_docx",
    description="요약 텍스트를 받아 docx 파일을 생성하고 파일 경로를 반환."
)

MakeUITool = StructuredTool.from_function(
    func=tool_make_ui,
    name="make_ui",
    description="역할 매핑(JSON)을 받아 정적 HTML 시각화를 생성하고 파일 경로를 반환."
)

TOOLS = [WebSearchTool, MakeDocxTool, MakeUITool]


# =========================
# 3) 공용 유틸
# =========================
def append_msg(state: GraphState, role: str, name: str, content: str):
    state["conv"]["messages"].append({"role": role, "name": name, "content": content})


def render_chat_history(state: GraphState) -> List[Any]:
    """
    LangChain 메시지 객체로 변환.
    - system 하나 고정 + 나머지 user/assistant를 순서대로.
    """
    msgs = [SystemMessage(
        content=(
            "당신은 팀 아이스브레이킹을 진행하고 역할을 합리적으로 배분하는 조력자입니다. "
            "간결하고 협조적으로 대화하세요. 필요한 경우 도구(web_search, make_docx, make_ui)를 사용합니다."
        )
    )]
    for m in state["conv"]["messages"]:
        if m["role"] == "user":
            msgs.append(HumanMessage(content=f'{m["name"]}: {m["content"]}'))
        elif m["role"] == "assistant":
            msgs.append(AIMessage(content=f'{m["name"]}: {m["content"]}'))
        elif m["role"] == "tool":
            # 도구 응답은 그대로 텍스트로 남김
            msgs.append(AIMessage(content=f'[TOOL:{m["name"]}] {m["content"]}'))
    return msgs


# =========================
# 4) 노드 구현 (에이전트별)
# =========================
def facilitator_node(state: GraphState) -> GraphState:
    """
    아이스브레이킹 질문 → 자기소개 유도 → 역할 힌트 탐색.
    필요 시 web_search 사용 가능(예: '해커톤 역할 best practice').
    """
    model = get_model().bind_tools(TOOLS)
    history = render_chat_history(state)
    topic = state["world"]["topic"]
    prompt = (
        f"주제: {topic}. 지금은 아이스브레이킹 단계입니다.\n"
        "- 팀원들에게 짧게 자기소개(기술 강점/흥미/하고 싶은 역할)를 부탁하고, "
        "한 번에 두 사람까지만 발언권을 줍니다.\n"
        "- 필요하면 web_search로 '해커톤 팀 역할 분배 best practice'를 간단히 찾아 요약해도 됩니다.\n"
        "- 대답은 짧고 또렷하게."
    )
    resp = model.invoke(history + [HumanMessage(content=prompt)])
    append_msg(state, "assistant", "Facilitator", resp.content)
    state["step"] = "member1"
    state["turn"] += 1
    return state


def member1_node(state: GraphState) -> GraphState:
    model = get_model()
    history = render_chat_history(state)
    name = state["world"]["members"][1]  # Member1
    prompt = (
        f"{name}의 차례입니다. 간단 자기소개와 강점 2개, 선호 역할 1개를 한국어로 말하세요. "
        "너무 길지 않게(3문장 이내)."
    )
    resp = model.invoke(history + [HumanMessage(content=prompt)])
    append_msg(state, "assistant", name, resp.content)
    state["step"] = "member2"
    state["turn"] += 1
    return state


def member2_node(state: GraphState) -> GraphState:
    model = get_model()
    history = render_chat_history(state)
    name = state["world"]["members"][2]  # Member2
    prompt = (
        f"{name}의 차례입니다. 간단 자기소개와 강점 2개, 선호 역할 1개를 한국어로 말하세요. "
        "너무 길지 않게(3문장 이내)."
    )
    resp = model.invoke(history + [HumanMessage(content=prompt)])
    append_msg(state, "assistant", name, resp.content)
    state["step"] = "scribe"
    state["turn"] += 1
    return state


def scribe_node(state: GraphState) -> GraphState:
    """
    Scribe: 지금까지 대화를 요약하고 초안 역할배정안을 제시.
    곧바로 docx와 html 산출물도 툴로 생성.
    """
    model = get_model().bind_tools([MakeDocxTool, MakeUITool])
    history = render_chat_history(state)
    prompt = (
        "지금까지 대화를 3줄로 요약하고, 다음 JSON 형식으로 역할 제안만 출력하세요.\n"
        "형식 예시:\n"
        "{\n  \"Member1\": \"Frontend\",\n  \"Member2\": \"ML Research\"\n}\n"
        "TeamLead(진행자/결정자)는 이미 존재한다고 가정.\n"
        "출력 순서: 먼저 3줄 요약, 다음 줄에 JSON만 단독으로."
    )
    resp = model.invoke(history + [HumanMessage(content=prompt)])
    append_msg(state, "assistant", "Scribe", resp.content)

    # JSON만 추출 (아주 단순한 파서)
    import json, re
    m = re.search(r"\{[\s\S]*\}", resp.content)
    roles_map: Dict[str, str] = {}
    if m:
        try:
            roles_map = json.loads(m.group(0))
        except Exception:
            roles_map = {}

    # 산출물 생성 (docx, html)
    if roles_map:
        # 오타 수정: "아이스브레이킹"
        summary_text = "아이스브레이킹 요약 및 역할 배정 초안:\n" + resp.content
        docx_path = tool_make_docx(summary_text)
        ui_path = tool_make_ui(roles_map)
        state["world"]["roles"].update(roles_map)
        state["world"]["artifacts"]["docx"] = docx_path
        state["world"]["artifacts"]["ui"] = ui_path
        append_msg(state, "tool", "make_docx", f"생성됨: {docx_path}")
        append_msg(state, "tool", "make_ui", f"생성됨: {ui_path}")
    else:
        append_msg(state, "tool", "make_docx", "JSON 파싱 실패로 문서 생성 생략")
        append_msg(state, "tool", "make_ui", "JSON 파싱 실패로 UI 생성 생략")

    state["step"] = "done"
    state["turn"] += 1
    return state


# =========================
# 5) Supervisor(라우팅) 함수
# =========================
def router(state: GraphState) -> str:
    """
    현재 step에 따라 다음 노드 선택.
    """
    step = state["step"]
    if step == "facilitate":
        return "facilitator"
    if step == "member1":
        return "member1"
    if step == "member2":
        return "member2"
    if step == "scribe":
        return "scribe"
    return END


# =========================
# 6) 그래프 조립
# =========================
def build_graph():
    graph = StateGraph(GraphState)
    graph.add_node("facilitator", facilitator_node)
    graph.add_node("member1", member1_node)
    graph.add_node("member2", member2_node)
    graph.add_node("scribe", scribe_node)

    graph.set_entry_point("facilitator")
    graph.add_conditional_edges("facilitator", router, {"member1": "member1"})
    graph.add_conditional_edges("member1", router, {"member2": "member2"})
    graph.add_conditional_edges("member2", router, {"scribe": "scribe"})
    graph.add_conditional_edges("scribe", router, {END: END})

    # 체크포인트(메모리) — 선택 사항: 실행마다 state를 스냅샷
    memory = MemorySaver()
    return graph.compile(checkpointer=memory)


# =========================
# 7) 데모 실행
# =========================
if __name__ == "__main__":
    app = build_graph()

    init_state: GraphState = {
        "world": {
            "topic": "아이스브레이킹을 통해 역할 정하기",
            "members": ["TeamLead", "Member1", "Member2"],
            "roles": {},  # Scribe 단계에서 채워짐
            "artifacts": {}
        },
        "conv": {
            "messages": [
                {"role": "user", "name": "TeamLead",
                 "content": "안녕하세요 팀! 가볍게 자기소개하고 오늘 맡고 싶은 역할 얘기해봐요."}
            ]
        },
        "step": "facilitate",
        "turn": 0
    }

    # ✅ MemorySaver 사용 시 필수: thread_id (옵션: checkpoint_ns)
    config = {"configurable": {"thread_id": "roles-demo-001", "checkpoint_ns": "v1"}}

    final = app.invoke(init_state, config=config)  # 한 바퀴 실행

    print("=== 대화 로그 ===")
    for m in final["conv"]["messages"]:
        print(f"[{m['role']}] {m['name']}: {m['content'][:400]}")

    print("\n=== 역할 배정(초안) ===")
    print(final["world"]["roles"])

    print("\n=== 산출물 ===")
    print(final["world"]["artifacts"])
