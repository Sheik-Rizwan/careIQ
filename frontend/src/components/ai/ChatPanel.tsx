/**
 * ChatPanel — Slide-in AI chatbot panel for caregiver and admin modes.
 */
import { useState, useRef, useEffect } from 'react';
import {
  Box, Drawer, Typography, TextField, IconButton, Chip, Paper,
  alpha, CircularProgress, Divider, Tooltip,
} from '@mui/material';
import {
  Send, Close, ThumbUp, ThumbDown, Mic, SmartToy, Person,
} from '@mui/icons-material';
import { useChatStore, ChatMessage } from '../../store/chatStore';
import { useUIStore } from '../../store/uiStore';
import { aiApi } from '../../api/client';
import { useVoiceInput } from '../../hooks/useVoiceInput';

interface ChatPanelProps {
  open: boolean;
  onClose: () => void;
  mode: 'caregiver' | 'admin';
}

const SUGGESTED_QUESTIONS = [
  'What are their allergies?',
  'What food do they prefer?',
  'What is their daily routine?',
  'What medications are they on?',
  'Any emotional triggers to be aware of?',
];

export default function ChatPanel({ open, onClose, mode }: ChatPanelProps) {
  const [input, setInput] = useState('');
  const { messages, isLoading, addMessage, setLoading, clearMessages } = useChatStore();
  const { activeResidentId } = useUIStore();
  const bottomRef = useRef<HTMLDivElement>(null);

  const { isRecording, isTranscribing, startRecording, stopRecording } = useVoiceInput({
    onTranscript: (text) => setInput(text),
  });

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const handleSend = async () => {
    if (!input.trim() || isLoading) return;
    const userMsg: ChatMessage = {
      id: Date.now().toString(),
      role: 'user',
      content: input.trim(),
      timestamp: new Date().toISOString(),
    };
    addMessage(userMsg);
    setInput('');
    setLoading(true);

    try {
      const history = messages.map((m) => ({ role: m.role, content: m.content }));

      if (mode === 'caregiver' && activeResidentId) {
        const { data } = await aiApi.chat(activeResidentId, {
          message: userMsg.content,
          conversation_history: history,
          stream: false,
        });
        addMessage({
          id: (Date.now() + 1).toString(),
          role: 'assistant',
          content: data.response,
          sources: data.sources,
          timestamp: new Date().toISOString(),
        });
      } else if (mode === 'admin') {
        const { data } = await aiApi.adminChat({
          message: userMsg.content,
          resident_id: activeResidentId || undefined,
          query_type: activeResidentId ? 'resident' : 'operational',
          conversation_history: history,
        });
        addMessage({
          id: (Date.now() + 1).toString(),
          role: 'assistant',
          content: data.response,
          sources: data.sources,
          timestamp: new Date().toISOString(),
        });
      }
    } catch (err: any) {
      addMessage({
        id: (Date.now() + 1).toString(),
        role: 'assistant',
        content: 'Sorry, I encountered an error. Please try again.',
        timestamp: new Date().toISOString(),
      });
    } finally {
      setLoading(false);
    }
  };

  const handleFeedback = async (messageId: string, feedback: 'helpful' | 'not_helpful') => {
    if (activeResidentId) {
      try {
        await aiApi.feedback(activeResidentId, { feedback });
        useChatStore.getState().setFeedback(messageId, feedback);
      } catch {}
    }
  };

  return (
    <Drawer
      anchor="right"
      open={open}
      onClose={onClose}
      variant="persistent"
      sx={{
        '& .MuiDrawer-paper': {
          width: 420,
          border: 'none',
          boxShadow: '-8px 0 32px rgba(0,0,0,0.12)',
        },
      }}
    >
      {/* Header */}
      <Box
        sx={{
          p: 2,
          background: 'linear-gradient(135deg, #1C252E 0%, #141A21 100%)',
          color: '#fff',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
        }}
      >
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
          <SmartToy sx={{ color: '#00A76F' }} />
          <Box>
            <Typography sx={{ fontWeight: 700, fontSize: 16 }}>
              CareIQ {mode === 'admin' ? 'Admin' : 'Care'} Assistant
            </Typography>
            <Typography sx={{ fontSize: 11, color: '#919EAB' }}>
              {activeResidentId ? 'Resident-scoped answers' : 'General queries'}
            </Typography>
          </Box>
        </Box>
        <IconButton onClick={onClose} sx={{ color: '#919EAB' }}>
          <Close />
        </IconButton>
      </Box>

      {/* Suggested questions */}
      {messages.length === 0 && (
        <Box sx={{ p: 2, display: 'flex', flexWrap: 'wrap', gap: 0.5 }}>
          <Typography sx={{ fontSize: 12, color: 'text.secondary', width: '100%', mb: 0.5 }}>
            Quick questions:
          </Typography>
          {SUGGESTED_QUESTIONS.map((q) => (
            <Chip
              key={q}
              label={q}
              size="small"
              variant="outlined"
              onClick={() => setInput(q)}
              sx={{
                fontSize: 11,
                cursor: 'pointer',
                borderColor: alpha('#00A76F', 0.3),
                '&:hover': { bgcolor: alpha('#00A76F', 0.08), borderColor: '#00A76F' },
              }}
            />
          ))}
        </Box>
      )}

      <Divider />

      {/* Messages */}
      <Box sx={{ flex: 1, overflowY: 'auto', p: 2, display: 'flex', flexDirection: 'column', gap: 1.5 }}>
        {messages.map((msg) => (
          <Box
            key={msg.id}
            sx={{
              display: 'flex',
              justifyContent: msg.role === 'user' ? 'flex-end' : 'flex-start',
              animation: 'fadeIn 0.3s ease-out',
            }}
          >
            <Paper
              elevation={0}
              sx={{
                maxWidth: '85%',
                p: 1.5,
                borderRadius: msg.role === 'user' ? '16px 16px 4px 16px' : '16px 16px 16px 4px',
                bgcolor: msg.role === 'user' ? alpha('#00A76F', 0.12) : '#F4F6F8',
                color: 'text.primary',
              }}
            >
              <Typography sx={{ fontSize: 13, lineHeight: 1.6, whiteSpace: 'pre-wrap' }}>
                {msg.content}
              </Typography>

              {/* Source badges */}
              {msg.sources && msg.sources.length > 0 && (
                <Box sx={{ mt: 1, display: 'flex', gap: 0.5, flexWrap: 'wrap' }}>
                  {msg.sources.map((s) => (
                    <Chip
                      key={s}
                      label={`From: ${s.replace('_', ' ').replace(/\b\w/g, (l) => l.toUpperCase())}`}
                      size="small"
                      sx={{
                        fontSize: 10,
                        height: 20,
                        bgcolor: alpha('#00A76F', 0.08),
                        color: '#007B55',
                        fontWeight: 600,
                      }}
                    />
                  ))}
                </Box>
              )}

              {/* Feedback buttons */}
              {msg.role === 'assistant' && !msg.feedback && (
                <Box sx={{ mt: 0.5, display: 'flex', gap: 0.5 }}>
                  <Tooltip title="Helpful">
                    <IconButton size="small" onClick={() => handleFeedback(msg.id, 'helpful')}>
                      <ThumbUp sx={{ fontSize: 14, color: '#919EAB' }} />
                    </IconButton>
                  </Tooltip>
                  <Tooltip title="Not helpful">
                    <IconButton size="small" onClick={() => handleFeedback(msg.id, 'not_helpful')}>
                      <ThumbDown sx={{ fontSize: 14, color: '#919EAB' }} />
                    </IconButton>
                  </Tooltip>
                </Box>
              )}
            </Paper>
          </Box>
        ))}
        {isLoading && (
          <Box sx={{ display: 'flex', gap: 1, alignItems: 'center', pl: 1 }}>
            <CircularProgress size={16} sx={{ color: '#00A76F' }} />
            <Typography sx={{ fontSize: 12, color: 'text.secondary' }}>Thinking...</Typography>
          </Box>
        )}
        <div ref={bottomRef} />
      </Box>

      {/* Input */}
      <Box sx={{ p: 2, borderTop: '1px solid', borderColor: 'divider', display: 'flex', gap: 1 }}>
        <IconButton
          onMouseDown={startRecording}
          onMouseUp={stopRecording}
          onMouseLeave={stopRecording}
          sx={{
            color: isRecording ? '#FF5630' : '#919EAB',
            animation: isRecording ? 'recording-pulse 1.5s infinite' : 'none',
            bgcolor: isRecording ? alpha('#FF5630', 0.08) : 'transparent',
          }}
        >
          <Mic />
        </IconButton>
        <TextField
          fullWidth
          size="small"
          placeholder={isTranscribing ? 'Transcribing...' : 'Ask about this resident...'}
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => e.key === 'Enter' && !e.shiftKey && handleSend()}
          disabled={isLoading || isTranscribing}
          sx={{ '& .MuiOutlinedInput-root': { borderRadius: '20px' } }}
        />
        <IconButton
          onClick={handleSend}
          disabled={!input.trim() || isLoading}
          sx={{ color: '#00A76F' }}
        >
          <Send />
        </IconButton>
      </Box>
    </Drawer>
  );
}
