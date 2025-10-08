import React, { useState, useCallback } from 'react';
import { 
  Card, 
  Upload, 
  Button, 
  Select, 
  Switch, 
  Form, 
  message, 
  Progress,
  Typography,
  Space,
  Divider,
  Alert
} from 'antd';
import { 
  InboxOutlined, 
  UploadOutlined, 
  FileTextOutlined,
  SettingOutlined,
  PlayCircleOutlined
} from '@ant-design/icons';
import { useNavigate } from 'react-router-dom';
import { useDropzone } from 'react-dropzone';
import styled from 'styled-components';
import { motion } from 'framer-motion';
import apiService from '../services/apiService';

const { Title, Text, Paragraph } = Typography;
const { Dragger } = Upload;
const { Option } = Select;

const UploadContainer = styled.div`
  .upload-card {
    border-radius: 12px;
    box-shadow: 0 4px 20px rgba(0, 0, 0, 0.1);
    border: none;
    margin-bottom: 24px;
  }
  
  .dropzone {
    border: 2px dashed #d9d9d9;
    border-radius: 8px;
    padding: 40px;
    text-align: center;
    background: #fafafa;
    transition: all 0.3s ease;
    cursor: pointer;
    
    &:hover {
      border-color: #1890ff;
      background: #f0f8ff;
    }
    
    &.active {
      border-color: #1890ff;
      background: #e6f7ff;
    }
  }
  
  .settings-card {
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    color: white;
    border: none;
    
    .ant-card-head-title {
      color: white;
    }
    
    .ant-form-item-label > label {
      color: white;
    }
  }
`;

const UploadPage = () => {
  const navigate = useNavigate();
  const [form] = Form.useForm();
  const [uploading, setUploading] = useState(false);
  const [progress, setProgress] = useState(0);
  const [currentTask, setCurrentTask] = useState(null);
  const [selectedFile, setSelectedFile] = useState(null);

  const onDrop = useCallback((acceptedFiles) => {
    const file = acceptedFiles[0];
    if (file && file.type === 'application/pdf') {
      setSelectedFile(file);
      message.success(`${file.name} 파일이 선택되었습니다.`);
    } else {
      message.error('PDF 파일만 업로드 가능합니다.');
    }
  }, []);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      'application/pdf': ['.pdf']
    },
    multiple: false
  });

  const handleUpload = async (values) => {
    if (!selectedFile) {
      message.error('파일을 선택해주세요.');
      return;
    }

    setUploading(true);
    setProgress(0);

    try {
      const formData = new FormData();
      formData.append('file', selectedFile);
      formData.append('model_name', values.model_name || 'gpt2');
      formData.append('use_llm', values.use_llm !== false);

      const response = await apiService.uploadFile(formData);
      const taskId = response.data.task_id;
      
      setCurrentTask(taskId);
      message.success('파일 업로드 완료! 처리 중...');
      
      // 폴링으로 상태 확인
      pollTaskStatus(taskId);
      
    } catch (error) {
      message.error('업로드 실패: ' + (error.response?.data?.detail || error.message));
      setUploading(false);
    }
  };

  const pollTaskStatus = async (taskId) => {
    const pollInterval = setInterval(async () => {
      try {
        const response = await apiService.getTaskStatus(taskId);
        const status = response.data;
        
        setProgress(status.progress * 100);
        
        if (status.status === 'completed') {
          clearInterval(pollInterval);
          setUploading(false);
          message.success('처리 완료!');
          navigate(`/results/${taskId}`);
        } else if (status.status === 'error') {
          clearInterval(pollInterval);
          setUploading(false);
          message.error('처리 중 오류 발생: ' + status.error);
        }
      } catch (error) {
        clearInterval(pollInterval);
        setUploading(false);
        message.error('상태 확인 실패: ' + error.message);
      }
    }, 1000);
  };

  const removeFile = () => {
    setSelectedFile(null);
    message.info('파일이 제거되었습니다.');
  };

  return (
    <UploadContainer>
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5 }}
      >
        <Title level={2}>파일 업로드</Title>
        <Paragraph type="secondary">
          학술 논문 PDF 파일을 업로드하여 표 데이터를 자동으로 추출하세요.
        </Paragraph>
      </motion.div>

      <Row gutter={[24, 24]} style={{ marginTop: '32px' }}>
        <Col xs={24} lg={16}>
          <motion.div
            initial={{ opacity: 0, x: -20 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ duration: 0.5, delay: 0.1 }}
          >
            <Card 
              title={
                <Space>
                  <FileTextOutlined />
                  PDF 파일 업로드
                </Space>
              }
              className="upload-card"
            >
              {!selectedFile ? (
                <div 
                  {...getRootProps()} 
                  className={`dropzone ${isDragActive ? 'active' : ''}`}
                >
                  <input {...getInputProps()} />
                  <InboxOutlined style={{ fontSize: '48px', color: '#1890ff', marginBottom: '16px' }} />
                  <Title level={4}>
                    {isDragActive ? '파일을 놓아주세요' : 'PDF 파일을 드래그하거나 클릭하여 업로드'}
                  </Title>
                  <Text type="secondary">
                    PDF 파일만 지원됩니다. 최대 50MB까지 업로드 가능합니다.
                  </Text>
                </div>
              ) : (
                <div style={{ textAlign: 'center', padding: '20px' }}>
                  <FileTextOutlined style={{ fontSize: '48px', color: '#52c41a', marginBottom: '16px' }} />
                  <Title level={4}>{selectedFile.name}</Title>
                  <Text type="secondary">
                    크기: {(selectedFile.size / 1024 / 1024).toFixed(2)} MB
                  </Text>
                  <br />
                  <Button 
                    type="link" 
                    danger 
                    onClick={removeFile}
                    style={{ marginTop: '16px' }}
                  >
                    파일 제거
                  </Button>
                </div>
              )}
            </Card>
          </motion.div>
        </Col>

        <Col xs={24} lg={8}>
          <motion.div
            initial={{ opacity: 0, x: 20 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ duration: 0.5, delay: 0.2 }}
          >
            <Card 
              title={
                <Space>
                  <SettingOutlined />
                  처리 설정
                </Space>
              }
              className="settings-card"
            >
              <Form
                form={form}
                layout="vertical"
                onFinish={handleUpload}
                initialValues={{
                  model_name: 'gpt2',
                  use_llm: true
                }}
              >
                <Form.Item
                  name="model_name"
                  label="LLM 모델"
                  tooltip="사용할 언어 모델을 선택하세요"
                >
                  <Select>
                    <Option value="gpt2">GPT-2 (기본)</Option>
                    <Option value="Qwen/Qwen2-0.5B-Instruct">Qwen2-0.5B</Option>
                  </Select>
                </Form.Item>

                <Form.Item
                  name="use_llm"
                  label="LLM 사용"
                  tooltip="LLM을 사용하여 구조화된 데이터를 생성합니다"
                  valuePropName="checked"
                >
                  <Switch />
                </Form.Item>

                <Form.Item>
                  <Button 
                    type="primary" 
                    htmlType="submit" 
                    loading={uploading}
                    disabled={!selectedFile}
                    block
                    size="large"
                    icon={<PlayCircleOutlined />}
                  >
                    {uploading ? '처리 중...' : '처리 시작'}
                  </Button>
                </Form.Item>
              </Form>
            </Card>
          </motion.div>
        </Col>
      </Row>

      {uploading && (
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.3 }}
        >
          <Card className="upload-card" style={{ marginTop: '24px' }}>
            <Title level={4}>처리 진행상황</Title>
            <Progress 
              percent={Math.round(progress)} 
              status={progress === 100 ? 'success' : 'active'}
              strokeColor={{
                '0%': '#108ee9',
                '100%': '#87d068',
              }}
            />
            <Text type="secondary">
              {currentTask && `작업 ID: ${currentTask}`}
            </Text>
          </Card>
        </motion.div>
      )}

      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5, delay: 0.3 }}
      >
        <Alert
          message="처리 과정 안내"
          description={
            <div>
              <p>1. PDF 파일을 업로드합니다</p>
              <p>2. 표와 텍스트를 자동으로 인식합니다</p>
              <p>3. LLM을 사용하여 구조화된 데이터를 생성합니다</p>
              <p>4. 결과를 JSON 형식으로 다운로드할 수 있습니다</p>
            </div>
          }
          type="info"
          showIcon
          style={{ marginTop: '24px' }}
        />
      </motion.div>
    </UploadContainer>
  );
};

export default UploadPage;