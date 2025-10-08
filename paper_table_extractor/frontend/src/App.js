import React from 'react';
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import { ConfigProvider } from 'antd';
import koKR from 'antd/locale/ko_KR';
import { Layout, theme } from 'antd';
import styled from 'styled-components';

import Header from './components/Header';
import Sidebar from './components/Sidebar';
import Dashboard from './components/Dashboard';
import UploadPage from './components/UploadPage';
import ResultsPage from './components/ResultsPage';
import './styles/App.css';

const { Content } = Layout;

const StyledLayout = styled(Layout)`
  min-height: 100vh;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
`;

const StyledContent = styled(Content)`
  margin: 24px;
  padding: 24px;
  background: rgba(255, 255, 255, 0.95);
  border-radius: 12px;
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.1);
  backdrop-filter: blur(10px);
  min-height: calc(100vh - 112px);
`;

function App() {
  const {
    token: { colorBgContainer, borderRadiusLG },
  } = theme.useToken();

  return (
    <ConfigProvider locale={koKR}>
      <Router>
        <StyledLayout>
          <Header />
          <Layout>
            <Sidebar />
            <StyledContent
              style={{
                background: colorBgContainer,
                borderRadius: borderRadiusLG,
              }}
            >
              <Routes>
                <Route path="/" element={<Dashboard />} />
                <Route path="/upload" element={<UploadPage />} />
                <Route path="/results/:taskId" element={<ResultsPage />} />
              </Routes>
            </StyledContent>
          </Layout>
        </StyledLayout>
      </Router>
    </ConfigProvider>
  );
}

export default App;