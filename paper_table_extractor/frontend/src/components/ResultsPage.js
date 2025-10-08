import React, { useState, useEffect } from 'react';
import { 
  Card, 
  Row, 
  Col, 
  Statistic, 
  Typography, 
  Button, 
  Space,
  Table,
  Tabs,
  Tag,
  Progress,
  Alert,
  Spin,
  message
} from 'antd';
import { 
  DownloadOutlined, 
  FileTextOutlined, 
  TableOutlined,
  ExperimentOutlined,
  BarChartOutlined,
  ReloadOutlined
} from '@ant-design/icons';
import { useParams, useNavigate } from 'react-router-dom';
import JSONPretty from 'react-json-pretty';
import styled from 'styled-components';
import { motion } from 'framer-motion';
import apiService from '../services/apiService';

const { Title, Text, Paragraph } = Typography;
const { TabPane } = Tabs;

const ResultsContainer = styled.div`
  .results-card {
    border-radius: 12px;
    box-shadow: 0 4px 20px rgba(0, 0, 0, 0.1);
    border: none;
    margin-bottom: 24px;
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
      font-size: 24px;
      font-weight: 600;
    }
  }
  
  .table-card {
    .ant-table-thead > tr > th {
      background: #f5f5f5;
      font-weight: 600;
    }
  }
`;

const ResultsPage = () => {
  const { taskId } = useParams();
  const navigate = useNavigate();
  const [loading, setLoading] = useState(true);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    fetchResult();
  }, [taskId]);

  const fetchResult = async () => {
    try {
      setLoading(true);
      const response = await apiService.getTaskResult(taskId);
      setResult(response.data);
      setError(null);
    } catch (err) {
      setError(err.response?.data?.detail || err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleDownload = async () => {
    try {
      const response = await apiService.downloadResult(taskId);
      const blob = new Blob([response.data], { type: 'application/json' });
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = `extraction_results_${taskId}.json`;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      window.URL.revokeObjectURL(url);
      message.success('파일이 다운로드되었습니다.');
    } catch (err) {
      message.error('다운로드 실패: ' + (err.response?.data?.detail || err.message));
    }
  };

  const getTableColumns = (tableData) => {
    if (!tableData || !tableData.raw_data || tableData.raw_data.length === 0) {
      return [];
    }

    const firstRow = tableData.raw_data[0];
    if (Array.isArray(firstRow)) {
      return firstRow.map((header, index) => ({
        title: header || `Column ${index + 1}`,
        dataIndex: index,
        key: index,
      }));
    } else if (typeof firstRow === 'object') {
      return Object.keys(firstRow).map((key) => ({
        title: key,
        dataIndex: key,
        key: key,
      }));
    }
    return [];
  };

  const getTableDataSource = (tableData) => {
    if (!tableData || !tableData.raw_data || tableData.raw_data.length === 0) {
      return [];
    }

    const data = tableData.raw_data;
    if (Array.isArray(data[0])) {
      return data.slice(1).map((row, index) => ({
        key: index,
        ...row.reduce((acc, cell, cellIndex) => {
          acc[cellIndex] = cell;
          return acc;
        }, {}),
      }));
    } else {
      return data.map((row, index) => ({
        key: index,
        ...row,
      }));
    }
  };

  if (loading) {
    return (
      <div style={{ textAlign: 'center', padding: '50px' }}>
        <Spin size="large" />
        <div style={{ marginTop: '16px' }}>
          <Text>결과를 불러오는 중...</Text>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <Alert
        message="오류 발생"
        description={error}
        type="error"
        showIcon
        action={
          <Button size="small" danger onClick={fetchResult}>
            다시 시도
          </Button>
        }
      />
    );
  }

  if (!result) {
    return (
      <Alert
        message="결과를 찾을 수 없습니다"
        description="요청한 작업의 결과가 존재하지 않습니다."
        type="warning"
        showIcon
      />
    );
  }

  const { paper_info, tables, experiments } = result;

  return (
    <ResultsContainer>
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5 }}
      >
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '24px' }}>
          <div>
            <Title level={2}>처리 결과</Title>
            <Text type="secondary">
              작업 ID: {taskId}
            </Text>
          </div>
          <Space>
            <Button 
              icon={<ReloadOutlined />} 
              onClick={fetchResult}
            >
              새로고침
            </Button>
            <Button 
              type="primary" 
              icon={<DownloadOutlined />} 
              onClick={handleDownload}
            >
              JSON 다운로드
            </Button>
          </Space>
        </div>
      </motion.div>

      {/* 통계 카드 */}
      <Row gutter={[24, 24]} style={{ marginBottom: '32px' }}>
        <Col xs={24} sm={12} lg={6}>
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.5, delay: 0.1 }}
          >
            <Card className="results-card stat-card">
              <Statistic
                title="총 페이지"
                value={paper_info?.total_pages || 0}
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
            <Card className="results-card stat-card">
              <Statistic
                title="추출된 표"
                value={paper_info?.total_tables || 0}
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
            <Card className="results-card stat-card">
              <Statistic
                title="실험 결과"
                value={experiments?.length || 0}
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
            <Card className="results-card stat-card">
              <Statistic
                title="총 메트릭"
                value={experiments?.reduce((sum, exp) => sum + (exp.metrics?.length || 0), 0) || 0}
                prefix={<BarChartOutlined />}
                valueStyle={{ color: '#fa8c16' }}
              />
            </Card>
          </motion.div>
        </Col>
      </Row>

      {/* 상세 결과 */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5, delay: 0.5 }}
      >
        <Card className="results-card">
          <Tabs defaultActiveKey="tables">
            <TabPane tab="추출된 표" key="tables">
              {tables && tables.length > 0 ? (
                tables.map((table, index) => (
                  <Card 
                    key={index}
                    title={`표 ${index + 1} (페이지 ${table.page_number})`}
                    size="small"
                    style={{ marginBottom: '16px' }}
                    extra={
                      <Space>
                        <Tag color="blue">
                          {table.structure?.rows || 0}행 × {table.structure?.columns || 0}열
                        </Tag>
                        <Tag color="green">
                          메트릭 {table.metrics?.length || 0}개
                        </Tag>
                        <Tag color="orange">
                          하이퍼파라미터 {table.hyperparameters?.length || 0}개
                        </Tag>
                      </Space>
                    }
                  >
                    {table.raw_data && table.raw_data.length > 0 ? (
                      <Table
                        columns={getTableColumns(table)}
                        dataSource={getTableDataSource(table)}
                        pagination={false}
                        size="small"
                        scroll={{ x: true }}
                      />
                    ) : (
                      <Text type="secondary">표 데이터가 없습니다.</Text>
                    )}
                  </Card>
                ))
              ) : (
                <Text type="secondary">추출된 표가 없습니다.</Text>
              )}
            </TabPane>
            
            <TabPane tab="실험 결과" key="experiments">
              {experiments && experiments.length > 0 ? (
                experiments.map((exp, index) => (
                  <Card 
                    key={index}
                    title={`실험 ${index + 1}: ${exp.model_name || 'Unknown'}`}
                    size="small"
                    style={{ marginBottom: '16px' }}
                  >
                    <Row gutter={[16, 16]}>
                      <Col span={12}>
                        <Text strong>실험 ID:</Text> {exp.experiment_id}
                      </Col>
                      <Col span={12}>
                        <Text strong>데이터셋:</Text> {exp.dataset || 'Unknown'}
                      </Col>
                    </Row>
                    
                    {exp.metrics && exp.metrics.length > 0 && (
                      <div style={{ marginTop: '16px' }}>
                        <Text strong>메트릭:</Text>
                        <div style={{ marginTop: '8px' }}>
                          {exp.metrics.map((metric, idx) => (
                            <Tag key={idx} color="blue" style={{ marginBottom: '4px' }}>
                              {metric.name}: {metric.value} {metric.unit || ''}
                            </Tag>
                          ))}
                        </div>
                      </div>
                    )}
                    
                    {exp.hyperparameters && exp.hyperparameters.length > 0 && (
                      <div style={{ marginTop: '16px' }}>
                        <Text strong>하이퍼파라미터:</Text>
                        <div style={{ marginTop: '8px' }}>
                          {exp.hyperparameters.map((param, idx) => (
                            <Tag key={idx} color="orange" style={{ marginBottom: '4px' }}>
                              {param.name}: {param.value}
                            </Tag>
                          ))}
                        </div>
                      </div>
                    )}
                  </Card>
                ))
              ) : (
                <Text type="secondary">실험 결과가 없습니다.</Text>
              )}
            </TabPane>
            
            <TabPane tab="원본 JSON" key="json">
              <JSONPretty
                data={result}
                style={{
                  backgroundColor: '#2d3748',
                  padding: '16px',
                  borderRadius: '8px',
                  fontSize: '12px',
                  color: '#e2e8f0'
                }}
              />
            </TabPane>
          </Tabs>
        </Card>
      </motion.div>
    </ResultsContainer>
  );
};

export default ResultsPage;