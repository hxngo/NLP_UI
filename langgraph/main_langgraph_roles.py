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


def tool_make_docx(summary: str, roles_json: Dict[str, str] = None, outdir: str = "./artifacts") -> str:
    """
    고품질 팀 역할 문서 생성: 상세한 포맷팅과 구조화된 내용
    """
    Path(outdir).mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = Path(outdir) / f"team_roles_{ts}.docx"
    
    doc = Document()
    
    # 제목 스타일링
    title = doc.add_heading("팀 역할 배정 보고서", level=1)
    title.alignment = 1  # 가운데 정렬
    
    # 부제목
    subtitle = doc.add_heading("아이스브레이킹 결과 및 역할 합의", level=2)
    
    # 생성 정보
    info_para = doc.add_paragraph()
    info_para.add_run("생성일시: ").bold = True
    info_para.add_run(datetime.now().strftime("%Y년 %m월 %d일 %H시 %M분"))
    info_para.add_run("\n문서 유형: ").bold = True
    info_para.add_run("팀 빌딩 및 역할 배정 결과서")
    
    # 구분선
    doc.add_paragraph("─" * 50)
    
    # 요약 섹션
    doc.add_heading("📋 아이스브레이킹 요약", level=2)
    summary_para = doc.add_paragraph(summary)
    summary_para.alignment = 0  # 왼쪽 정렬
    
    # 역할 배정 섹션
    if roles_json:
        doc.add_heading("👥 팀 역할 배정", level=2)
        
        # 역할 테이블 생성
        table = doc.add_table(rows=1, cols=3)
        table.style = 'Table Grid'
        
        # 헤더
        hdr_cells = table.rows[0].cells
        hdr_cells[0].text = '팀원'
        hdr_cells[1].text = '배정 역할'
        hdr_cells[2].text = '담당 영역'
        
        # 헤더 스타일링
        for cell in hdr_cells:
            for paragraph in cell.paragraphs:
                for run in paragraph.runs:
                    run.bold = True
        
        # 역할 데이터 추가
        role_descriptions = {
            "프로젝트 관리": "전체 프로젝트 기획 및 일정 관리",
            "디자인": "UI/UX 디자인 및 사용자 경험 설계",
            "프론트엔드": "사용자 인터페이스 개발",
            "백엔드": "서버 및 데이터베이스 개발",
            "ML Research": "머신러닝 모델 연구 및 개발",
            "데이터 분석": "데이터 수집, 분석 및 시각화",
            "QA": "품질 보증 및 테스트",
            "DevOps": "배포 및 인프라 관리"
        }
        
        for name, role in roles_json.items():
            row_cells = table.add_row().cells
            row_cells[0].text = name
            row_cells[1].text = role
            row_cells[2].text = role_descriptions.get(role, "상세 담당 영역 미정")
    
    # 추가 섹션
    doc.add_heading("📝 다음 단계", level=2)
    next_steps = doc.add_paragraph()
    next_steps.add_run("1. ").bold = True
    next_steps.add_run("각 역할별 세부 업무 계획 수립\n")
    next_steps.add_run("2. ").bold = True
    next_steps.add_run("팀 커뮤니케이션 채널 설정\n")
    next_steps.add_run("3. ").bold = True
    next_steps.add_run("정기 미팅 일정 조율\n")
    next_steps.add_run("4. ").bold = True
    next_steps.add_run("프로젝트 마일스톤 정의")
    
    # 푸터
    doc.add_paragraph("─" * 50)
    footer = doc.add_paragraph()
    footer.add_run("이 문서는 AI 기반 팀 빌딩 도구로 자동 생성되었습니다.").italic = True
    footer.alignment = 1  # 가운데 정렬
    
    doc.save(path.as_posix())
    return path.as_posix()


def tool_make_ui(roles_json: Dict[str, str], summary: str = "", outdir: str = "./artifacts") -> str:
    """
    고품질 대시보드: 현대적이고 반응형 HTML/CSS로 역할 보드 생성
    """
    Path(outdir).mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = Path(outdir) / f"roles_board_{ts}.html"
    
    # 역할별 색상 매핑
    role_colors = {
        "프로젝트 관리": "#3B82F6",  # 파란색
        "디자인": "#EC4899",         # 핑크색
        "프론트엔드": "#10B981",     # 초록색
        "백엔드": "#F59E0B",         # 주황색
        "ML Research": "#8B5CF6",    # 보라색
        "데이터 분석": "#06B6D4",    # 청록색
        "QA": "#EF4444",             # 빨간색
        "DevOps": "#6B7280"          # 회색
    }
    
    # 역할별 아이콘
    role_icons = {
        "프로젝트 관리": "📊",
        "디자인": "🎨",
        "프론트엔드": "💻",
        "백엔드": "⚙️",
        "ML Research": "🤖",
        "데이터 분석": "📈",
        "QA": "🔍",
        "DevOps": "🚀"
    }
    
    # 역할별 설명
    role_descriptions = {
        "프로젝트 관리": "전체 프로젝트 기획 및 일정 관리",
        "디자인": "UI/UX 디자인 및 사용자 경험 설계",
        "프론트엔드": "사용자 인터페이스 개발",
        "백엔드": "서버 및 데이터베이스 개발",
        "ML Research": "머신러닝 모델 연구 및 개발",
        "데이터 분석": "데이터 수집, 분석 및 시각화",
        "QA": "품질 보증 및 테스트",
        "DevOps": "배포 및 인프라 관리"
    }
    
    # 역할 카드 생성
    role_cards = "\n".join([
        f'''<div class="role-card" style="border-left: 4px solid {role_colors.get(role, "#6B7280")};">
            <div class="role-header">
                <span class="role-icon">{role_icons.get(role, "👤")}</span>
                <span class="member-name">{name}</span>
            </div>
            <div class="role-title">{role}</div>
            <div class="role-description">{role_descriptions.get(role, "상세 담당 영역 미정")}</div>
        </div>'''
        for name, role in roles_json.items()
    ])
    
    # 고급 CSS 스타일
    css = """
    * { margin: 0; padding: 0; box-sizing: border-box; }
    
    body {
        font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        min-height: 100vh;
        padding: 20px;
        color: #333;
    }
    
    .container {
        max-width: 1200px;
        margin: 0 auto;
        background: rgba(255, 255, 255, 0.95);
        border-radius: 20px;
        box-shadow: 0 20px 40px rgba(0, 0, 0, 0.1);
        backdrop-filter: blur(10px);
        overflow: hidden;
    }
    
    .header {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        padding: 40px;
        text-align: center;
    }
    
    .header h1 {
        font-size: 2.5rem;
        font-weight: 700;
        margin-bottom: 10px;
        text-shadow: 0 2px 4px rgba(0, 0, 0, 0.3);
    }
    
    .header p {
        font-size: 1.1rem;
        opacity: 0.9;
    }
    
    .content {
        padding: 40px;
    }
    
    .summary-section {
        background: #f8fafc;
        border-radius: 15px;
        padding: 25px;
        margin-bottom: 30px;
        border-left: 5px solid #3B82F6;
    }
    
    .summary-title {
        font-size: 1.3rem;
        font-weight: 600;
        color: #1e40af;
        margin-bottom: 15px;
        display: flex;
        align-items: center;
        gap: 10px;
    }
    
    .summary-text {
        line-height: 1.6;
        color: #4b5563;
    }
    
    .roles-grid {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
        gap: 20px;
        margin-bottom: 30px;
    }
    
    .role-card {
        background: white;
        border-radius: 15px;
        padding: 25px;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.05);
        transition: all 0.3s ease;
        border: 1px solid #e5e7eb;
    }
    
    .role-card:hover {
        transform: translateY(-5px);
        box-shadow: 0 10px 25px rgba(0, 0, 0, 0.1);
    }
    
    .role-header {
        display: flex;
        align-items: center;
        gap: 12px;
        margin-bottom: 15px;
    }
    
    .role-icon {
        font-size: 1.5rem;
    }
    
    .member-name {
        font-weight: 600;
        font-size: 1.1rem;
        color: #1f2937;
    }
    
    .role-title {
        font-size: 1.2rem;
        font-weight: 700;
        color: #1f2937;
        margin-bottom: 10px;
    }
    
    .role-description {
        color: #6b7280;
        line-height: 1.5;
        font-size: 0.95rem;
    }
    
    .footer {
        background: #f9fafb;
        padding: 20px;
        text-align: center;
        color: #6b7280;
        border-top: 1px solid #e5e7eb;
    }
    
    .stats {
        display: flex;
        justify-content: center;
        gap: 30px;
        margin-top: 20px;
    }
    
    .stat-item {
        text-align: center;
    }
    
    .stat-number {
        font-size: 2rem;
        font-weight: 700;
        color: #3B82F6;
    }
    
    .stat-label {
        font-size: 0.9rem;
        color: #6b7280;
        margin-top: 5px;
    }
    
    @media (max-width: 768px) {
        .header h1 { font-size: 2rem; }
        .content { padding: 20px; }
        .roles-grid { grid-template-columns: 1fr; }
        .stats { flex-direction: column; gap: 15px; }
    }
    """
    
    # 통계 정보
    total_members = len(roles_json)
    unique_roles = len(set(roles_json.values()))
    
    html = f"""<!DOCTYPE html>
<html lang="ko">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>팀 역할 대시보드</title>
    <style>{css}</style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🎯 팀 역할 대시보드</h1>
            <p>아이스브레이킹을 통해 합의된 팀 역할 배정</p>
        </div>
        
        <div class="content">
            {f'<div class="summary-section"><div class="summary-title">📋 아이스브레이킹 요약</div><div class="summary-text">{summary}</div></div>' if summary else ''}
            
            <div class="roles-grid">
                {role_cards}
            </div>
        </div>
        
        <div class="footer">
            <div class="stats">
                <div class="stat-item">
                    <div class="stat-number">{total_members}</div>
                    <div class="stat-label">총 팀원</div>
                </div>
                <div class="stat-item">
                    <div class="stat-number">{unique_roles}</div>
                    <div class="stat-label">역할 유형</div>
                </div>
                <div class="stat-item">
                    <div class="stat-number">{datetime.now().strftime("%m/%d")}</div>
                    <div class="stat-label">생성일</div>
                </div>
            </div>
            <p style="margin-top: 15px; font-size: 0.9rem;">
                🤖 AI 기반 팀 빌딩 도구로 자동 생성 | {datetime.now().strftime("%Y년 %m월 %d일 %H시 %M분")}
            </p>
        </div>
    </div>
</body>
</html>"""
    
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
def load_prompt(prompt_file: str) -> str:
    """프롬프트 파일을 읽어서 반환"""
    prompt_path = Path(__file__).parent / "prompts" / prompt_file
    try:
        return prompt_path.read_text(encoding="utf-8").strip()
    except FileNotFoundError:
        print(f"Warning: 프롬프트 파일을 찾을 수 없습니다: {prompt_path}")
        return ""


def append_msg(state: GraphState, role: str, name: str, content: str):
    state["conv"]["messages"].append({"role": role, "name": name, "content": content})


def render_chat_history(state: GraphState) -> List[Any]:
    """
    LangChain 메시지 객체로 변환.
    - system 하나 고정 + 나머지 user/assistant를 순서대로.
    """
    system_prompt = load_prompt("system_prompt.txt")
    msgs = [SystemMessage(content=system_prompt)]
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
def teamlead_node(state: GraphState) -> GraphState:
    """
    팀장: 아이스브레이킹 질문 → 자기소개 유도 → 역할 힌트 탐색.
    필요 시 web_search 사용 가능(예: '해커톤 역할 best practice').
    """
    model = get_model().bind_tools(TOOLS)
    history = render_chat_history(state)
    topic = state["world"]["topic"]
    prompt_template = load_prompt("teamlead_prompt.txt")
    prompt = prompt_template.format(topic=topic)
    resp = model.invoke(history + [HumanMessage(content=prompt)])
    append_msg(state, "assistant", "TeamLead", resp.content)
    state["step"] = "member1"
    state["turn"] += 1
    return state


def member1_node(state: GraphState) -> GraphState:
    model = get_model()
    history = render_chat_history(state)
    name = state["world"]["members"][1]  # Member1
    prompt_template = load_prompt("member_prompt.txt")
    prompt = prompt_template.format(name=name)
    resp = model.invoke(history + [HumanMessage(content=prompt)])
    append_msg(state, "assistant", name, resp.content)
    state["step"] = "member2"
    state["turn"] += 1
    return state


def member2_node(state: GraphState) -> GraphState:
    model = get_model()
    history = render_chat_history(state)
    name = state["world"]["members"][2]  # Member2
    prompt_template = load_prompt("member_prompt.txt")
    prompt = prompt_template.format(name=name)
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
    prompt = load_prompt("scribe_prompt.txt")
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

    # 산출물 생성 (docx, html) - 개선된 버전
    if roles_map:
        # 요약 텍스트 추출 (JSON 제외)
        summary_text = resp.content.split('{')[0].strip() if '{' in resp.content else resp.content
        
        # 고품질 문서 생성
        docx_path = tool_make_docx(summary_text, roles_map)
        ui_path = tool_make_ui(roles_map, summary_text)
        
        state["world"]["roles"].update(roles_map)
        state["world"]["artifacts"]["docx"] = docx_path
        state["world"]["artifacts"]["ui"] = ui_path
        append_msg(state, "tool", "make_docx", f"고품질 문서 생성됨: {docx_path}")
        append_msg(state, "tool", "make_ui", f"대시보드 생성됨: {ui_path}")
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
        return "teamlead"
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
    graph.add_node("teamlead", teamlead_node)
    graph.add_node("member1", member1_node)
    graph.add_node("member2", member2_node)
    graph.add_node("scribe", scribe_node)

    graph.set_entry_point("teamlead")
    graph.add_conditional_edges("teamlead", router, {"member1": "member1"})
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
        print(f"[{m['role']}] {m['name']}: {m['content']}")
        print("-" * 80)  # 구분선 추가

    print("\n=== 역할 배정(초안) ===")
    print(final["world"]["roles"])

    print("\n=== 산출물 ===")
    print(final["world"]["artifacts"])
