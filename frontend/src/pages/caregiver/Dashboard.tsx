/**
 * Caregiver Dashboard — resident grid, health alerts, quick notes.
 */
import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import {
  Box, Typography, Card, CardContent, Grid, Avatar, Chip, TextField,
  Button, alpha, Skeleton, Badge, IconButton, Tooltip,
} from '@mui/material';
import {
  Warning, Error as ErrorIcon, Mic, Send, LocalHospital,
  Restaurant, AccessTime,
} from '@mui/icons-material';
import { residentsApi } from '../../api/client';
import VoiceInput from '../../components/voice/VoiceInput';
import { useUIStore } from '../../store/uiStore';

export default function CaregiverDashboard() {
  const navigate = useNavigate();
  const { setActiveResidentId } = useUIStore();
  const [noteText, setNoteText] = useState('');
  const [selectedResidentId, setSelectedResidentId] = useState<string | null>(null);
  const [submittingNote, setSubmittingNote] = useState(false);

  const { data, isLoading } = useQuery({
    queryKey: ['residents'],
    queryFn: () => residentsApi.list({ page_size: 50 }).then((r) => r.data),
  });

  const handleViewResident = (id: string) => {
    setActiveResidentId(id);
    navigate(`/caregiver/residents/${id}`);
  };

  const handleAddNote = async () => {
    if (!noteText.trim() || !selectedResidentId) return;
    setSubmittingNote(true);
    try {
      await residentsApi.addNote(selectedResidentId, { note_text: noteText });
      setNoteText('');
      setSelectedResidentId(null);
    } catch {}
    setSubmittingNote(false);
  };

  return (
    <Box sx={{ animation: 'fadeIn 0.4s ease-out' }}>
      <Box sx={{ mb: 4 }}>
        <Typography variant="h3" sx={{ fontWeight: 800, mb: 0.5 }}>
          Good {new Date().getHours() < 12 ? 'Morning' : new Date().getHours() < 17 ? 'Afternoon' : 'Evening'} 👋
        </Typography>
        <Typography sx={{ color: 'text.secondary', fontSize: 16 }}>
          Here are your assigned residents for today
        </Typography>
      </Box>

      {/* Quick Note Input */}
      <Card sx={{ mb: 4, borderRadius: '16px', border: '1px solid', borderColor: 'divider' }}>
        <CardContent sx={{ p: 3 }}>
          <Typography sx={{ fontWeight: 600, mb: 1.5, fontSize: 14, color: 'text.secondary', textTransform: 'uppercase', letterSpacing: 0.5 }}>
            Quick Note
          </Typography>
          <Box sx={{ display: 'flex', gap: 1.5, alignItems: 'flex-start' }}>
            <TextField
              multiline
              rows={2}
              fullWidth
              placeholder="Type a note or use voice input..."
              value={noteText}
              onChange={(e) => setNoteText(e.target.value)}
              sx={{ '& .MuiOutlinedInput-root': { borderRadius: '12px' } }}
            />
            <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1 }}>
              <VoiceInput onTranscript={(text) => setNoteText(text)} size="small" />
              <Button
                variant="contained"
                size="small"
                onClick={handleAddNote}
                disabled={!noteText.trim() || !selectedResidentId || submittingNote}
                sx={{ minWidth: 40, borderRadius: '8px' }}
              >
                <Send sx={{ fontSize: 18 }} />
              </Button>
            </Box>
          </Box>
          {!selectedResidentId && noteText && (
            <Typography sx={{ mt: 1, fontSize: 12, color: '#FFAB00' }}>
              Select a resident below to attach this note
            </Typography>
          )}
        </CardContent>
      </Card>

      {/* Resident Grid */}
      <Grid container spacing={3}>
        {isLoading
          ? Array.from({ length: 6 }).map((_, i) => (
              <Grid item xs={12} sm={6} md={4} key={i}>
                <Card sx={{ borderRadius: '16px', p: 3 }}>
                  <Skeleton variant="circular" width={56} height={56} sx={{ mb: 2 }} />
                  <Skeleton variant="text" width="60%" height={24} />
                  <Skeleton variant="text" width="40%" height={20} />
                </Card>
              </Grid>
            ))
          : data?.residents?.map((resident: any) => (
              <Grid item xs={12} sm={6} md={4} key={resident.id}>
                <Card
                  onClick={() => {
                    setSelectedResidentId(resident.id);
                    handleViewResident(resident.id);
                  }}
                  sx={{
                    borderRadius: '16px',
                    cursor: 'pointer',
                    transition: 'all 0.2s',
                    border: selectedResidentId === resident.id ? '2px solid #00A76F' : '1px solid transparent',
                    '&:hover': {
                      transform: 'translateY(-4px)',
                      boxShadow: '0 12px 24px -4px rgba(145,158,171,0.16)',
                    },
                  }}
                >
                  <CardContent sx={{ p: 3 }}>
                    <Box sx={{ display: 'flex', alignItems: 'center', gap: 2, mb: 2 }}>
                      <Avatar
                        src={resident.photo_url}
                        sx={{
                          width: 56, height: 56,
                          background: 'linear-gradient(135deg, #00A76F 0%, #5BE49B 100%)',
                          fontSize: 20, fontWeight: 700,
                        }}
                      >
                        {resident.first_name[0]}{resident.last_name[0]}
                      </Avatar>
                      <Box sx={{ flex: 1 }}>
                        <Typography sx={{ fontWeight: 700, fontSize: 16 }}>
                          {resident.full_name}
                        </Typography>
                        <Typography sx={{ color: 'text.secondary', fontSize: 13 }}>
                          Room {resident.room_number || 'N/A'}
                        </Typography>
                      </Box>
                    </Box>

                    <Box sx={{ display: 'flex', gap: 0.5, flexWrap: 'wrap' }}>
                      <Chip
                        label={resident.status}
                        size="small"
                        sx={{
                          bgcolor: resident.status === 'active' ? alpha('#22C55E', 0.12) : alpha('#919EAB', 0.12),
                          color: resident.status === 'active' ? '#118D57' : '#637381',
                          fontWeight: 600, fontSize: 11,
                        }}
                      />
                      <Chip
                        icon={<AccessTime sx={{ fontSize: '14px !important' }} />}
                        label={resident.gender}
                        size="small"
                        variant="outlined"
                        sx={{ fontSize: 11 }}
                      />
                    </Box>
                  </CardContent>
                </Card>
              </Grid>
            ))}
      </Grid>
    </Box>
  );
}
