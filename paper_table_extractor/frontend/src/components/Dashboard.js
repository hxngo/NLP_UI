import React, { useState, useEffect } from 'react';
import { 
  Row, 
  Col, 
  Card, 
  Statistic, 
  Typography, 
  Button, 
  Space,
  Progress,
  List,
  Avatar,
  Tag
} from 'antd';
import { 
  FileTextOutlined, 
  TableOutlined, 
  ExperimentOutlined,
  DownloadOutlined,
  ClockCircleOutlined,
  CheckCircleOutlined,
  ExclamationCircleOutlined
} from '@ant-design/icons';
import { useNavigate } from 'react-router-dom';
import styled from 'styled-components';
import { motion } from 'framer-motion';

const { Title, Text } = Typography;

const DashboardContainer = styled.div`
  .dashboard-card {
    border-radius: 12px;
    box-shadow: 0 4px 20px rgba(0, 0, 0, 0.1);
    border: none;
    transition: all 0.3s ease;
    
    &:hover {
      transform: translateY(-2px);
      box-shadow: 0 8px 30px rgba(0, 0, 0, 0.15);
    }
  }
  
  .stat-card {
    text-align: center;
    padding: 24px;
    
    .ant-statistic-title {
      color: #666;
      font-size: 14px;
      margin-bottom: 8px;
    }
    
    .ant-statistic-content {
      color: #1890ff;
      font-size: 28px;
      font-weight: 600;
    }
  }
`;

const Dashboard = () => {
  const navigate = useNavigate();
  const [stats, setStats] = useState({
    totalProcessed: 0,
    totalTables: 0,
    totalExperiments: 0,
    successRate: 0
  });
  const [recentTasks, setRecentTasks] = useState([]);

  useEffect(() => {
    // 실제로는 API에서 데이터를 가져옴
    setStats({
      totalProcessed: 42,
      totalTables: 156,
      totalExperiments: 89,
      successRate: 94.2
    });
    
    setRecentTasks([
      {
        id: '1',
        filename: 'research_paper_2024.pdf',
        status: 'completed',
        tables: 3,
        experiments: 2,
        timestamp: '2024-01-15 14:30'
      },
      {
        id: '2',
        filename: 'ml_survey.pdf',
        status: 'processing',
        tables: 0,
        experiments: 0,
        timestamp: '2024-01-15 14:25'
      },
      {
        id: '3',
        filename: 'nlp_benchmark.pdf',
        status: 'completed',
        tables: 5,
        experiments: 4,
        timestamp: '2024-01-15 14:20'
      }
    ]);
  }, []);

  const getStatusColor = (status) => {
    switch (status) {
      case 'completed': return 'success';
      case 'processing': return 'processing';
      case 'error': return 'error';
      default: return 'default';
    }
  };

  const getStatusIcon = (status) => {
    switch (status) {
      case 'completed': return <CheckCircleOutlined />;
      case 'processing': return <ClockCircleOutlined />;
      case 'error': return <ExclamationCircleOutlined />;
      default: return <ClockCircleOutlined />;
    }
  };

  return (
    <DashboardContainer>
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5 }}
      >
        <Title level={2}>대시보드</Title>
        <Text type="secondary">
          논문 표 추출 시스템의 현재 상태와 최근 활동을 확인하세요.
        </Text>
      </motion.div>

      <Row gutter={[24, 24]} style={{ marginTop: '32px' }}>
        <Col xs={24} sm={12} lg={6}>
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.5, delay: 0.1 }}
          >
            <Card className="dashboard-card stat-card">
              <Statistic
                title="처리된 논문"
                value={stats.totalProcessed}
                prefix={<FileTextOutlined />}
                valueStyle={{ color: '#1890ff' }}
              />
            </Card>
          </motion.div>
        </Col>
        
        <Col xs={24} sm={12} lg={6}>
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.5, delay: 0.2 }}
          >
            <Card className="dashboard-card stat-card">
              <Statistic
                title="추출된 표"
                value={stats.totalTables}
                prefix={<TableOutlined />}
                valueStyle={{ color: '#52c41a' }}
              />
            </Card>
          </motion.div>
        </Col>
        
        <Col xs={24} sm={12} lg={6}>
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.5, delay: 0.3 }}
          >
            <Card className="dashboard-card stat-card">
              <Statistic
                title="실험 결과"
                value={stats.totalExperiments}
                prefix={<ExperimentOutlined />}
                valueStyle={{ color: '#722ed1' }}
              />
            </Card>
          </motion.div>
        </Col>
        
        <Col xs={24} sm={12} lg={6}>
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.5, delay: 0.4 }}
          >
            <Card className="dashboard-card stat-card">
              <Statistic
                title="성공률"
                value={stats.successRate}
                suffix="%"
                valueStyle={{ color: '#fa8c16' }}
              />
              <Progress 
                percent={stats.successRate} 
                size="small" 
                strokeColor="#fa8c16"
                style={{ marginTop: '8px' }}
              />
            </Card>
          </motion.div>
        </Col>
      </Row>

      <Row gutter={[24, 24]} style={{ marginTop: '32px' }}>
        <Col xs={24} lg={16}>
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.5, delay: 0.5 }}
          >
            <Card 
              title="최근 처리 작업" 
              className="dashboard-card"
              extra={
                <Button type="link" onClick={() => navigate('/history')}>
                  전체 보기
                </Button>
              }
            >
              <List
                dataSource={recentTasks}
                renderItem={(item) => (
                  <List.Item
                    actions={[
                      <Button 
                        type="link" 
                        icon={<DownloadOutlined />}
                        disabled={item.status !== 'completed'}
                      >
                        다운로드
                      </Button>
                    ]}
                  >
                    <List.Item.Meta
                      avatar={
                        <Avatar 
                          icon={getStatusIcon(item.status)} 
                          style={{ 
                            backgroundColor: item.status === 'completed' ? '#52c41a' : 
                                           item.status === 'processing' ? '#1890ff' : '#ff4d4f'
                          }}
                        />
                      }
                      title={item.filename}
                      description={
                        <Space>
                          <Tag color={getStatusColor(item.status)}>
                            {item.status === 'completed' ? '완료' : 
                             item.status === 'processing' ? '처리중' : '오류'}
                          </Tag>
                          <Text type="secondary">
                            표 {item.tables}개, 실험 {item.experiments}개
                          </Text>
                          <Text type="secondary">{item.timestamp}</Text>
                        </Space>
                      }
                    />
                  </List.Item>
                )}
              />
            </Card>
          </motion.div>
        </Col>
        
        <Col xs={24} lg={8}>
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.5, delay: 0.6 }}
          >
            <Card 
              title="빠른 시작" 
              className="dashboard-card"
            >
              <Space direction="vertical" style={{ width: '100%' }}>
                <Button 
                  type="primary" 
                  size="large" 
                  block
                  onClick={() => navigate('/upload')}
                  style={{ height: '48px' }}
                >
                  <UploadOutlined /> 새 파일 업로드
                </Button>
                <Button 
                  size="large" 
                  block
                  onClick={() => navigate('/history')}
                  style={{ height: '48px' }}
                >
                  <HistoryOutlined /> 처리 기록 보기
                </Button>
                <Button 
                  size="large" 
                  block
                  onClick={() => navigate('/analytics')}
                  style={{ height: '48px' }}
                >
                  <BarChartOutlined /> 분석 통계
                </Button>
              </Space>
            </Card>
          </motion.div>
        </Col>
      </Row>
    </DashboardContainer>
  );
};

export default Dashboard;