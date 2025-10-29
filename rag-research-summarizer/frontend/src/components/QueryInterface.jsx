import React, { useState } from 'react';
import {
  Box, TextField, Button, Typography, CircularProgress, Paper,
  Chip, Stack, Switch, FormControlLabel, Divider
} from '@mui/material';
import SearchIcon from '@mui/icons-material/Search';
import ReactMarkdown from 'react-markdown';
import axios from 'axios';

const API_URL = process.env.REACT_APP_API_URL || 'http://localhost:5000';

function QueryInterface() {
  const [query, setQuery] = useState('');
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [useWebSearch, setUseWebSearch] = useState(true);
  const [useVectorStore, setUseVectorStore] = useState(true);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!query.trim()) return;

    setLoading(true);
    setResult(null);

    try {
      const response = await axios.post(`${API_URL}/api/query`, {
        query,
        use_web_search: useWebSearch,
        use_vector_store: useVectorStore
      });

      setResult(response.data);
    } catch (error) {
      console.error('Query error:', error);
      setResult({
        success: false,
        error: error.response?.data?.error || 'Failed to process query'
      });
    } finally {
      setLoading(false);
    }
  };

  return (
    <Box>
      <Typography variant="h5" gutterBottom>
        Ask a Research Question
      </Typography>
      <Typography variant="body2" color="text.secondary" sx={{ mb: 3 }}>
        Query combines academic papers (arXiv) and real-time web information
      </Typography>

      <form onSubmit={handleSubmit}>
        <TextField
          fullWidth
          multiline
          rows={3}
          label="Enter your research query"
          placeholder="e.g., Tell me about Mistral AI and its recent developments"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          sx={{ mb: 2 }}
        />

        <Stack direction="row" spacing={2} sx={{ mb: 2 }}>
          <FormControlLabel
            control={<Switch checked={useVectorStore} onChange={(e) => setUseVectorStore(e.target.checked)} />}
            label="Academic Papers"
          />
          <FormControlLabel
            control={<Switch checked={useWebSearch} onChange={(e) => setUseWebSearch(e.target.checked)} />}
            label="Web Search"
          />
        </Stack>

        <Button
          type="submit"
          variant="contained"
          startIcon={loading ? <CircularProgress size={20} /> : <SearchIcon />}
          disabled={loading || !query.trim()}
          fullWidth
          size="large"
        >
          {loading ? 'Searching...' : 'Search'}
        </Button>
      </form>

      {result && (
        <Paper elevation={1} sx={{ mt: 4, p: 3 }}>
          {result.success ? (
            <>
              <Typography variant="h6" gutterBottom>
                Summary
              </Typography>
              <Box sx={{ mb: 3, '& p': { mb: 2 } }}>
                <ReactMarkdown>{result.summary}</ReactMarkdown>
              </Box>

              <Divider sx={{ my: 3 }} />

              {result.sources.academic.length > 0 && (
                <>
                  <Typography variant="h6" gutterBottom>
                    Academic Sources ({result.sources.academic.length})
                  </Typography>
                  <Stack spacing={1} sx={{ mb: 3 }}>
                    {result.sources.academic.map((source, idx) => (
                      <Paper key={idx} variant="outlined" sx={{ p: 2 }}>
                        <Typography variant="subtitle2">{source.id}</Typography>
                        <Typography variant="body2" color="text.secondary">
                          {source.title}
                        </Typography>
                        {source.url && (
                          <Typography variant="caption">
                            <a href={source.url} target="_blank" rel="noopener noreferrer">
                              View Source
                            </a>
                          </Typography>
                        )}
                      </Paper>
                    ))}
                  </Stack>
                </>
              )}

              {result.sources.web.length > 0 && (
                <>
                  <Typography variant="h6" gutterBottom>
                    Web Sources ({result.sources.web.length})
                  </Typography>
                  <Stack spacing={1}>
                    {result.sources.web.map((source, idx) => (
                      <Paper key={idx} variant="outlined" sx={{ p: 2 }}>
                        <Typography variant="subtitle2">{source.id}</Typography>
                        <Typography variant="body2">{source.title}</Typography>
                        <Typography variant="caption" color="text.secondary">
                          {source.date} •{' '}
                          <a href={source.url} target="_blank" rel="noopener noreferrer">
                            {source.url}
                          </a>
                        </Typography>
                      </Paper>
                    ))}
                  </Stack>
                </>
              )}
            </>
          ) : (
            <Typography color="error">{result.error}</Typography>
          )}
        </Paper>
      )}
    </Box>
  );
}

export default QueryInterface;
