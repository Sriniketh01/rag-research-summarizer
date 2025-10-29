import React, { useState, useCallback } from 'react';
import {
  Box, Typography, Paper, Button, LinearProgress, Alert, Stack, TextField
} from '@mui/material';
import CloudUploadIcon from '@mui/icons-material/CloudUpload';
import { useDropzone } from 'react-dropzone';
import axios from 'axios';

const API_URL = process.env.REACT_APP_API_URL || 'http://localhost:5000';

function DocumentUpload() {
  const [uploading, setUploading] = useState(false);
  const [uploadResult, setUploadResult] = useState(null);
  const [metadata, setMetadata] = useState({ title: '', authors: '' });

  const onDrop = useCallback(async (acceptedFiles) => {
    if (acceptedFiles.length === 0) return;

    const file = acceptedFiles[0];
    setUploading(true);
    setUploadResult(null);

    try {
      const formData = new FormData();
      formData.append('file', file);
      formData.append('metadata', JSON.stringify({
        title: metadata.title || file.name,
        authors: metadata.authors,
        source: 'manual_upload'
      }));

      const response = await axios.post(`${API_URL}/api/upload`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      });

      setUploadResult({
        success: true,
        message: response.data.message,
        details: response.data
      });
      setMetadata({ title: '', authors: '' });
    } catch (error) {
      console.error('Upload error:', error);
      setUploadResult({
        success: false,
        message: error.response?.data?.error || 'Upload failed'
      });
    } finally {
      setUploading(false);
    }
  }, [metadata]);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: { 'application/pdf': ['.pdf'], 'text/plain': ['.txt'] },
    maxFiles: 1
  });

  return (
    <Box>
      <Typography variant="h5" gutterBottom>
        Upload Research Papers
      </Typography>
      <Typography variant="body2" color="text.secondary" sx={{ mb: 3 }}>
        Upload PDF or TXT files to add to your knowledge base
      </Typography>

      <Stack spacing={2} sx={{ mb: 3 }}>
        <TextField
          fullWidth
          label="Document Title (optional)"
          value={metadata.title}
          onChange={(e) => setMetadata({ ...metadata, title: e.target.value })}
        />
        <TextField
          fullWidth
          label="Authors (optional)"
          value={metadata.authors}
          onChange={(e) => setMetadata({ ...metadata, authors: e.target.value })}
        />
      </Stack>

      <Paper
        {...getRootProps()}
        sx={{
          p: 4,
          textAlign: 'center',
          border: '2px dashed',
          borderColor: isDragActive ? 'primary.main' : 'divider',
          bgcolor: isDragActive ? 'action.hover' : 'background.paper',
          cursor: 'pointer',
          transition: 'all 0.2s'
        }}
      >
        <input {...getInputProps()} />
        <CloudUploadIcon sx={{ fontSize: 48, color: 'action.disabled', mb: 2 }} />
        <Typography variant="h6" gutterBottom>
          {isDragActive ? 'Drop file here' : 'Drag & drop a PDF file here'}
        </Typography>
        <Typography variant="body2" color="text.secondary">
          or click to select a file
        </Typography>
        <Typography variant="caption" color="text.secondary" sx={{ mt: 1, display: 'block' }}>
          Supported formats: PDF, TXT
        </Typography>
      </Paper>

      {uploading && (
        <Box sx={{ mt: 2 }}>
          <LinearProgress />
          <Typography variant="body2" align="center" sx={{ mt: 1 }}>
            Processing and indexing document...
          </Typography>
        </Box>
      )}

      {uploadResult && (
        <Alert severity={uploadResult.success ? 'success' : 'error'} sx={{ mt: 2 }}>
          {uploadResult.message}
          {uploadResult.success && uploadResult.details && (
            <Typography variant="caption" component="div" sx={{ mt: 1 }}>
              • Document ID: {uploadResult.details.document_id}<br />
              • Chunks created: {uploadResult.details.chunks_created}
            </Typography>
          )}
        </Alert>
      )}

      <Paper sx={{ mt: 4, p: 3, bgcolor: 'action.hover' }}>
        <Typography variant="h6" gutterBottom>
          📋 How it works
        </Typography>
        <Typography variant="body2" component="div">
          1. Upload your research paper<br />
          2. System extracts and chunks the text<br />
          3. Generates embeddings for each chunk<br />
          4. Indexes in vector store for fast retrieval<br />
          5. Ready for querying in seconds!
        </Typography>
      </Paper>
    </Box>
  );
}

export default DocumentUpload;
