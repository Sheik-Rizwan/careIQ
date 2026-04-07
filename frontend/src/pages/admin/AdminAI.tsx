/**
 * Admin AI — full-page admin chatbot with query type selector.
 */
import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import {
  Box, Typography, Card, CardContent, TextField, Button, Chip,
  Select, MenuItem, FormControl, InputLabel, alpha,
} from '@mui/material';
import { SmartToy, Send } from '@mui/icons-material';
import { aiApi, residentsApi } from '../../api/client';
import VoiceInput from '../../components/voice/VoiceInput';

interface Message {
  role: 'user' | 'assistant';
  content: string;
  sources?: string[];
}

export default function AdminAI() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState('');
  const [queryType, setQueryType] = useState('operational');
  const [residentId, setResidentId] = useState('');
  const [loading, setLoading] = useState(false);

  const { data: residentsData } = useQuery({
    queryKey: ['residents-for-ai'],
    queryFn: () => residentsApi.list({ page_size: 200 }).then((r) => r.data),
  });

  const handleSend = async () => {
    if (!input.trim()) return;
    const userMsg: Message = { role: 'user', content: input };
    setMessages((m) => [...m, userMsg]);
    setInput('');
    setLoading(true);

    try {
      const { data } = await aiApi.adminChat({
        message: userMsg.content,
        resident_id: residentId || undefined,
        query_type: queryType,
        conversation_history: messages.map((m) => ({
          role: m.role,
          content: m.content,
        })),
      });
      setMessages((m) => [
        ...m,
        {
          role: 'assistant',
          content: data.response,
          sources: data.sources,
        },
      ]);
    } catch {
      setMessages((m) => [
        ...m,
        { role: 'assistant', content: 'Error processing your query.' },
      ]);
    }
    setLoading(false);
  };

  return (
    <Box
      sx={{
        animation: 'fadeIn 0.3s ease-out',
        height: 'calc(100vh - 48px)',
        display: 'flex',
        flexDirection: 'column',
      }}
    >
      <Box sx={{ display: 'flex', alignItems: 'center', gap: 2, mb: 3 }}>
        <SmartToy sx={{ fontSize: 32, color: '#00A76F' }} />
        <Box>
          <Typography variant="h3" sx={{ fontWeight: 800 }}>
            AI Assistant
          </Typography>
          <Typography sx={{ color: 'text.secondary' }}>
            Ask about residents or staff activity
          </Typography>
        </Box>
      </Box>

      {/* Mode selector */}
      <Card
        sx={{
          mb: 2,
          borderRadius: '12px',
          p: 2,
          display: 'flex',
          gap: 2,
          alignItems: 'center',
        }}
      >
        <FormControl size="small" sx={{ minWidth: 200 }}>
          <InputLabel>Query Type</InputLabel>
          <Select
            value={queryType}
            onChange={(e) => setQueryType(e.target.value)}
            label="Query Type"
            sx={{ borderRadius: '8px' }}
          >
            <MenuItem value="operational">
              Operational (Staff Activity)
            </MenuItem>
            <MenuItem value="resident">Resident Profile</MenuItem>
          </Select>
        </FormControl>
        {queryType === 'resident' && (
          <FormControl size="small" sx={{ minWidth: 250 }}>
            <InputLabel>Select Resident</InputLabel>
            <Select
              value={residentId}
              onChange={(e) => setResidentId(e.target.value)}
              label="Select Resident"
              sx={{ borderRadius: '8px' }}
            >
              {(residentsData?.residents || []).map((r: any) => (
                <MenuItem key={r.id} value={r.id}>
                  {r.full_name} — Room {r.room_number}
                </MenuItem>
              ))}
            </Select>
          </FormControl>
        )}
      </Card>

      {/* Messages area */}
      <Card
        sx={{
          flex: 1,
          borderRadius: '16px',
          display: 'flex',
          flexDirection: 'column',
          overflow: 'hidden',
        }}
      >
        <CardContent
          sx={{
            flex: 1,
            overflowY: 'auto',
            p: 3,
            display: 'flex',
            flexDirection: 'column',
            gap: 2,
          }}
        >
          {messages.length === 0 && (
            <Box
              sx={{ textAlign: 'center', py: 8, color: 'text.secondary' }}
            >
              <SmartToy
                sx={{ fontSize: 48, color: '#919EAB', mb: 2 }}
              />
              <Typography sx={{ fontWeight: 600, mb: 1 }}>
                Ask me anything
              </Typography>
              <Typography sx={{ fontSize: 14 }}>
                Try: &quot;Which caregivers attended Margaret today?&quot;
                or &quot;How many AI queries did Sarah make?&quot;
              </Typography>
            </Box>
          )}
          {messages.map((msg, i) => (
            <Box
              key={i}
              sx={{
                display: 'flex',
                justifyContent:
                  msg.role === 'user' ? 'flex-end' : 'flex-start',
              }}
            >
              <Box
                sx={{
                  maxWidth: '75%',
                  p: 2,
                  borderRadius:
                    msg.role === 'user'
                      ? '16px 16px 4px 16px'
                      : '16px 16px 16px 4px',
                  bgcolor:
                    msg.role === 'user'
                      ? alpha('#00A76F', 0.12)
                      : '#F4F6F8',
                }}
              >
                <Typography
                  sx={{
                    fontSize: 14,
                    lineHeight: 1.7,
                    whiteSpace: 'pre-wrap',
                  }}
                >
                  {msg.content}
                </Typography>
                {msg.sources && (
                  <Box
                    sx={{ mt: 1, display: 'flex', gap: 0.5 }}
                  >
                    {msg.sources.map((s) => (
                      <Chip
                        key={s}
                        label={s}
                        size="small"
                        sx={{
                          fontSize: 10,
                          height: 20,
                          bgcolor: alpha('#00A76F', 0.08),
                          color: '#007B55',
                        }}
                      />
                    ))}
                  </Box>
                )}
              </Box>
            </Box>
          ))}
          {loading && (
            <Typography
              sx={{ fontSize: 13, color: 'text.secondary' }}
            >
              Thinking...
            </Typography>
          )}
        </CardContent>
        <Box
          sx={{
            p: 2,
            borderTop: '1px solid',
            borderColor: 'divider',
            display: 'flex',
            gap: 1,
          }}
        >
          <VoiceInput
            onTranscript={(t) => setInput(t)}
            size="small"
          />
          <TextField
            fullWidth
            size="small"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) =>
              e.key === 'Enter' && !e.shiftKey && handleSend()
            }
            placeholder="Ask a question..."
            sx={{
              '& .MuiOutlinedInput-root': {
                borderRadius: '20px',
              },
            }}
          />
          <Button
            variant="contained"
            onClick={handleSend}
            disabled={!input.trim() || loading}
            sx={{
              borderRadius: '20px',
              minWidth: 48,
              background:
                'linear-gradient(135deg, #00A76F, #007B55)',
            }}
          >
            <Send />
          </Button>
        </Box>
      </Card>
    </Box>
  );
}
