/**
 * ResidentView — Tabbed resident profile (read-only for caregivers) + notes.
 */
import { useState, useEffect } from 'react';
import { useParams } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import {
  Box, Typography, Card, CardContent, Tabs, Tab, Chip, Avatar,
  TextField, Button, List, ListItem, ListItemText, Divider, alpha,
  Skeleton,
} from '@mui/material';
import { Send, Warning } from '@mui/icons-material';
import { residentsApi } from '../../api/client';
import VoiceInput from '../../components/voice/VoiceInput';
import { useUIStore } from '../../store/uiStore';

export default function ResidentView() {
  const { id } = useParams<{ id: string }>();
  const [tab, setTab] = useState(0);
  const [noteText, setNoteText] = useState('');
  const [isCritical, setIsCritical] = useState(false);
  const { setActiveResidentId } = useUIStore();

  useEffect(() => { if (id) setActiveResidentId(id); }, [id]);

  const { data: dashboard, isLoading } = useQuery({
    queryKey: ['resident-dashboard', id],
    queryFn: () => residentsApi.getDashboard(id!).then((r) => r.data),
    enabled: !!id,
  });

  const { data: notes, refetch: refetchNotes } = useQuery({
    queryKey: ['resident-notes', id],
    queryFn: () => residentsApi.getNotes(id!).then((r) => r.data),
    enabled: !!id,
  });

  const handleAddNote = async () => {
    if (!noteText.trim() || !id) return;
    await residentsApi.addNote(id, { note_text: noteText, is_critical: isCritical });
    setNoteText('');
    setIsCritical(false);
    refetchNotes();
  };

  if (isLoading) return <Skeleton variant="rectangular" height={400} sx={{ borderRadius: '16px' }} />;

  const resident = dashboard?.resident;
  if (!resident) return <Typography>Resident not found</Typography>;

  return (
    <Box sx={{ animation: 'fadeIn 0.3s ease-out' }}>
      {/* Header */}
      <Card sx={{ mb: 3, borderRadius: '16px', overflow: 'visible' }}>
        <CardContent sx={{ p: 3, display: 'flex', alignItems: 'center', gap: 3 }}>
          <Avatar
            src={resident.photo_url}
            sx={{ width: 72, height: 72, background: 'linear-gradient(135deg, #00A76F 0%, #5BE49B 100%)', fontSize: 28, fontWeight: 700 }}
          >
            {resident.first_name[0]}{resident.last_name[0]}
          </Avatar>
          <Box sx={{ flex: 1 }}>
            <Typography variant="h4">{resident.full_name}</Typography>
            <Typography sx={{ color: 'text.secondary' }}>Room {resident.room_number} • {resident.gender} • DOB: {resident.dob}</Typography>
          </Box>
          <Chip label={resident.status} color={resident.status === 'active' ? 'success' : 'default'} sx={{ fontWeight: 600 }} />
        </CardContent>
      </Card>

      {/* Tabs */}
      <Card sx={{ borderRadius: '16px' }}>
        <Tabs value={tab} onChange={(_, v) => setTab(v)} sx={{ px: 3, pt: 1, '& .MuiTab-root': { fontWeight: 600, textTransform: 'none', fontSize: 14 }, '& .Mui-selected': { color: '#00A76F' }, '& .MuiTabs-indicator': { backgroundColor: '#00A76F' } }}>
          <Tab label="Personal" />
          <Tab label="Medical" />
          <Tab label="Meals" />
          <Tab label="Medications" />
          <Tab label="Preferences" />
          <Tab label="Lifestyle" />
          <Tab label="Notes" />
        </Tabs>
        <Divider />
        <CardContent sx={{ p: 3 }}>
          {tab === 0 && (
            <Box sx={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 2 }}>
              {[
                ['Full Name', resident.full_name], ['Date of Birth', resident.dob],
                ['Gender', resident.gender], ['Room', resident.room_number],
                ['Status', resident.status], ['Emergency Contact', resident.emergency_contact_name],
                ['Emergency Phone', resident.emergency_contact_phone], ['Admitted', new Date(resident.admitted_at).toLocaleDateString()],
              ].map(([label, value]) => (
                <Box key={label as string}>
                  <Typography sx={{ fontSize: 12, color: 'text.secondary', fontWeight: 600, textTransform: 'uppercase', letterSpacing: 0.5 }}>{label}</Typography>
                  <Typography sx={{ fontWeight: 500 }}>{value || 'Not specified'}</Typography>
                </Box>
              ))}
            </Box>
          )}

          {tab === 1 && dashboard?.medical && (
            <Box>
              <Typography sx={{ fontWeight: 600, mb: 1 }}>Conditions</Typography>
              <Box sx={{ display: 'flex', gap: 0.5, flexWrap: 'wrap', mb: 2 }}>
                {(dashboard.medical.conditions || []).map((c: string) => <Chip key={c} label={c} size="small" color="warning" variant="outlined" />)}
              </Box>
              <Typography sx={{ fontWeight: 600, mb: 1 }}>Allergies</Typography>
              <Box sx={{ display: 'flex', gap: 0.5, flexWrap: 'wrap', mb: 2 }}>
                {(dashboard.medical.allergies || []).map((a: any, i: number) => <Chip key={i} label={typeof a === 'string' ? a : a.name} size="small" color="error" icon={<Warning />} />)}
              </Box>
              <Typography sx={{ fontWeight: 600, mb: 1 }}>Care Instructions</Typography>
              <Typography sx={{ color: 'text.secondary' }}>{dashboard.medical.care_instructions || 'None specified'}</Typography>
              <Typography sx={{ fontWeight: 600, mt: 2, mb: 1 }}>GP</Typography>
              <Typography sx={{ color: 'text.secondary' }}>{dashboard.medical.gp_name} — {dashboard.medical.gp_phone}</Typography>
            </Box>
          )}

          {tab === 2 && (
            <Box>
              {(dashboard?.todays_meals || []).length > 0 ? dashboard.todays_meals.map((m: any) => (
                <Box key={m.id} sx={{ mb: 2, p: 2, borderRadius: '8px', bgcolor: alpha('#00A76F', 0.04) }}>
                  <Chip label={m.meal_type} size="small" sx={{ fontWeight: 600, mb: 1 }} />
                  <Typography sx={{ fontSize: 14 }}>{JSON.stringify(m.assigned_items)}</Typography>
                  {m.notes && <Typography sx={{ fontSize: 12, color: 'text.secondary', mt: 0.5 }}>{m.notes}</Typography>}
                </Box>
              )) : <Typography sx={{ color: 'text.secondary' }}>No meals assigned for today</Typography>}
            </Box>
          )}

          {tab === 3 && (
            <Box>
              {(dashboard?.todays_medications || []).length > 0 ? dashboard.todays_medications.map((m: any) => (
                <Box key={m.id} sx={{ mb: 2, p: 2, borderRadius: '8px', border: '1px solid', borderColor: 'divider' }}>
                  <Typography sx={{ fontWeight: 600 }}>{m.medication_name}</Typography>
                  <Typography sx={{ fontSize: 13, color: 'text.secondary' }}>{m.dosage} — {m.frequency}</Typography>
                  <Box sx={{ display: 'flex', gap: 0.5, mt: 1 }}>
                    {(m.time_of_day || []).map((t: string) => <Chip key={t} label={t} size="small" variant="outlined" />)}
                  </Box>
                </Box>
              )) : <Typography sx={{ color: 'text.secondary' }}>No active medications</Typography>}
            </Box>
          )}

          {tab === 4 && dashboard?.preferences && (
            <Box>
              <Typography sx={{ fontWeight: 600, mb: 1 }}>Food Likes</Typography>
              <Box sx={{ display: 'flex', gap: 0.5, flexWrap: 'wrap', mb: 2 }}>
                {(dashboard.preferences.food_likes || []).map((f: string) => <Chip key={f} label={f} size="small" color="success" variant="outlined" />)}
              </Box>
              <Typography sx={{ fontWeight: 600, mb: 1 }}>Food Dislikes</Typography>
              <Box sx={{ display: 'flex', gap: 0.5, flexWrap: 'wrap', mb: 2 }}>
                {(dashboard.preferences.food_dislikes || []).map((f: string) => <Chip key={f} label={f} size="small" color="error" variant="outlined" />)}
              </Box>
              <Typography sx={{ fontWeight: 600, mb: 1 }}>Daily Routine</Typography>
              <Typography sx={{ color: 'text.secondary' }}>{dashboard.preferences.daily_routine || 'Not specified'}</Typography>
            </Box>
          )}

          {tab === 5 && dashboard?.lifestyle && (
            <Box>
              <Typography sx={{ fontWeight: 600, mb: 1 }}>Hobbies</Typography>
              <Box sx={{ display: 'flex', gap: 0.5, flexWrap: 'wrap', mb: 2 }}>
                {(dashboard.lifestyle.hobbies || []).map((h: string) => <Chip key={h} label={h} size="small" sx={{ bgcolor: alpha('#8E33FF', 0.08), color: '#5119B7' }} />)}
              </Box>
              <Typography sx={{ fontWeight: 600, mb: 1 }}>Personality</Typography>
              <Box sx={{ display: 'flex', gap: 0.5, flexWrap: 'wrap', mb: 2 }}>
                {(dashboard.lifestyle.personality_traits || []).map((t: string) => <Chip key={t} label={t} size="small" variant="outlined" />)}
              </Box>
              <Typography sx={{ fontWeight: 600, mb: 1 }}>Life History</Typography>
              <Typography sx={{ color: 'text.secondary' }}>{dashboard.lifestyle.life_history || 'Not specified'}</Typography>
            </Box>
          )}

          {tab === 6 && (
            <Box>
              {/* Add Note */}
              <Box sx={{ display: 'flex', gap: 1, mb: 3 }}>
                <TextField multiline rows={2} fullWidth placeholder="Add a note..." value={noteText}
                  onChange={(e) => setNoteText(e.target.value)} sx={{ '& .MuiOutlinedInput-root': { borderRadius: '12px' } }} />
                <Box sx={{ display: 'flex', flexDirection: 'column', gap: 0.5 }}>
                  <VoiceInput onTranscript={(t) => setNoteText(t)} size="small" />
                  <Button variant="contained" size="small" onClick={handleAddNote} disabled={!noteText.trim()} sx={{ minWidth: 36, borderRadius: '8px' }}>
                    <Send sx={{ fontSize: 16 }} />
                  </Button>
                </Box>
              </Box>

              {/* Notes list */}
              <List>
                {(notes || []).map((note: any) => (
                  <ListItem key={note.id} sx={{ px: 0, borderBottom: '1px solid', borderColor: 'divider', alignItems: 'flex-start' }}>
                    <ListItemText
                      primary={
                        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                          {note.is_critical && <Chip label="CRITICAL" size="small" color="error" sx={{ fontSize: 10, height: 20 }} />}
                          <Typography sx={{ fontSize: 14 }}>{note.note_text}</Typography>
                        </Box>
                      }
                      secondary={`By ${note.author_name || 'Unknown'} • ${new Date(note.created_at).toLocaleString()}`}
                    />
                  </ListItem>
                ))}
              </List>
            </Box>
          )}
        </CardContent>
      </Card>
    </Box>
  );
}
