import React from 'react';
import { Layout, Menu } from 'antd';
import { 
  DashboardOutlined, 
  UploadOutlined, 
  HistoryOutlined,
  SettingOutlined,
  BarChartOutlined
} from '@ant-design/icons';
import { useNavigate, useLocation } from 'react-router-dom';
import styled from 'styled-components';

const { Sider } = Layout;

const StyledSider = styled(Sider)`
  background: rgba(255, 255, 255, 0.1) !important;
  backdrop-filter: blur(10px);
  border-right: 1px solid rgba(255, 255, 255, 0.2);
  
  .ant-layout-sider-children {
    background: transparent;
  }
  
  .ant-menu {
    background: transparent;
    border-right: none;
  }
  
  .ant-menu-item {
    color: rgba(255, 255, 255, 0.8);
    margin: 4px 8px;
    border-radius: 8px;
    
    &:hover {
      background: rgba(255, 255, 255, 0.1);
      color: white;
    }
    
    &.ant-menu-item-selected {
      background: rgba(255, 255, 255, 0.2);
      color: white;
    }
  }
  
  .ant-menu-item-icon {
    color: inherit;
  }
`;

const Sidebar = () => {
  const navigate = useNavigate();
  const location = useLocation();

  const menuItems = [
    {
      key: '/',
      icon: <DashboardOutlined />,
      label: '대시보드',
    },
    {
      key: '/upload',
      icon: <UploadOutlined />,
      label: '파일 업로드',
    },
    {
      key: '/history',
      icon: <HistoryOutlined />,
      label: '처리 기록',
    },
    {
      key: '/analytics',
      icon: <BarChartOutlined />,
      label: '분석 통계',
    },
    {
      key: '/settings',
      icon: <SettingOutlined />,
      label: '설정',
    },
  ];

  const handleMenuClick = ({ key }) => {
    navigate(key);
  };

  return (
    <StyledSider width={200} theme="dark">
      <Menu
        mode="inline"
        selectedKeys={[location.pathname]}
        items={menuItems}
        onClick={handleMenuClick}
        style={{ marginTop: '24px' }}
      />
    </StyledSider>
  );
};

export default Sidebar;