import React from 'react';
import { Layout, Typography, Space, Button } from 'antd';
import { FileTextOutlined, GithubOutlined } from '@ant-design/icons';
import styled from 'styled-components';

const { Header: AntHeader } = Layout;
const { Title, Text } = Typography;

const StyledHeader = styled(AntHeader)`
  background: rgba(255, 255, 255, 0.1);
  backdrop-filter: blur(10px);
  border-bottom: 1px solid rgba(255, 255, 255, 0.2);
  padding: 0 24px;
  display: flex;
  align-items: center;
  justify-content: space-between;
`;

const Logo = styled.div`
  display: flex;
  align-items: center;
  gap: 12px;
  color: white;
`;

const HeaderActions = styled.div`
  display: flex;
  align-items: center;
  gap: 16px;
`;

const Header = () => {
  return (
    <StyledHeader>
      <Logo>
        <FileTextOutlined style={{ fontSize: '24px', color: '#fff' }} />
        <div>
          <Title level={3} style={{ color: 'white', margin: 0 }}>
            논문 표 추출기
          </Title>
          <Text style={{ color: 'rgba(255, 255, 255, 0.8)', fontSize: '12px' }}>
            Paper Table Extractor
          </Text>
        </div>
      </Logo>
      
      <HeaderActions>
        <Button 
          type="text" 
          icon={<GithubOutlined />} 
          style={{ color: 'white' }}
          href="https://github.com"
          target="_blank"
        >
          GitHub
        </Button>
        <Button 
          type="primary" 
          ghost
          style={{ 
            borderColor: 'white', 
            color: 'white',
            background: 'rgba(255, 255, 255, 0.1)'
          }}
        >
          API 문서
        </Button>
      </HeaderActions>
    </StyledHeader>
  );
};

export default Header;