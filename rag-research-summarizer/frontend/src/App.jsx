import React, { useState } from 'react';
import {
  Container, Box, Typography, AppBar, Toolbar, Tab, Tabs, Paper
} from '@mui/material';
import QueryInterface from './components/QueryInterface';
import DocumentUpload from './components/DocumentUpload';
import './styles/App.css';

function TabPanel({ children, value, index }) {
  return (
    <div hidden={value !== index}>
      {value === index && <Box sx={{ p: 3 }}>{children}</Box>}
    </div>
  );
}

function App() {
  const [tabValue, setTabValue] = useState(0);

  return (
    <div className="App">
      <AppBar position="static">
        <Toolbar>
          <Typography variant="h6" component="div" sx={{ flexGrow: 1 }}>
            RAG Research Summarizer
          </Typography>
        </Toolbar>
      </AppBar>

      <Container maxWidth="lg" sx={{ mt: 4 }}>
        <Paper elevation={2}>
          <Tabs value={tabValue} onChange={(e, v) => setTabValue(v)} centered>
            <Tab label="Query Research" />
            <Tab label="Upload Documents" />
          </Tabs>

          <TabPanel value={tabValue} index={0}>
            <QueryInterface />
          </TabPanel>

          <TabPanel value={tabValue} index={1}>
            <DocumentUpload />
          </TabPanel>
        </Paper>

        <Box sx={{ mt: 4, textAlign: 'center', color: 'text.secondary' }}>
          <Typography variant="body2">
            Powered by AWS Bedrock • Dual-Source RAG • Academic + Web Search
          </Typography>
        </Box>
      </Container>
    </div>
  );
}

export default App;
