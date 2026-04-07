/**
 * Admin Resident Create — Multi-tab creation form with voice input.
 */
import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Box, Typography, Card, CardContent, Tabs, Tab, TextField, Button,
  Chip, Divider, alpha, Alert, Grid, MenuItem,
} from '@mui/material';
import { Save, ArrowBack } from '@mui/icons-material';
import { residentsApi } from '../../api/client';
import VoiceInput from '../../components/voice/VoiceInput';

export default function ResidentCreate() {
  const navigate = useNavigate();
  const [tab, setTab] = useState(0);
  const [error, setError] = useState('');
  const [saving, setSaving] = useState(false);
  const [form, setForm] = useState({
    first_name: '', last_name: '', dob: '', gender: 'prefer_not_to_say',
    room_number: '', emergency_contact_name: '', emergency_contact_phone: '',
    // Medical
    conditions: [] as string[], allergies: [] as any[], gp_name: '', gp_phone: '', care_instructions: '',
    // Preferences
    food_likes: [] as string[], food_dislikes: [] as string[],
    dietary_flags: [] as string[], daily_routine: '', language_primary: 'English',
    // Lifestyle
    hobbies: [] as string[], personality_traits: [] as string[], life_history: '',
  });

  const [tagInput, setTagInput] = useState('');

  const updateField = (key: string, value: any) => setForm((p) => ({ ...p, [key]: value }));
  const addTag = (field: string) => {
    if (tagInput.trim()) {
      updateField(field, [...(form as any)[field], tagInput.trim()]);
      setTagInput('');
    }
  };
  const removeTag = (field: string, idx: number) => {
    updateField(field, (form as any)[field].filter((_: any, i: number) => i !== idx));
  };

  const handleSave = async () => {
    if (!form.first_name || !form.last_name || !form.dob) {
      setError('Name and date of birth are required.');
      return;
    }
    setSaving(true);
    setError('');
    try {
      const { data: resident } = await residentsApi.create({
        first_name: form.first_name, last_name: form.last_name,
        dob: form.dob, gender: form.gender, room_number: form.room_number,
        emergency_contact_name: form.emergency_contact_name,
        emergency_contact_phone: form.emergency_contact_phone,
      });
      // Save sub-resources
      if (form.conditions.length || form.care_instructions || form.gp_name) {
        await residentsApi.updateMedical(resident.id, {
          conditions: form.conditions, allergies: form.allergies,
          gp_name: form.gp_name, gp_phone: form.gp_phone, care_instructions: form.care_instructions,
        });
      }
      if (form.food_likes.length || form.daily_routine) {
        await residentsApi.updatePreferences(resident.id, {
          food_likes: form.food_likes, food_dislikes: form.food_dislikes,
          dietary_flags: form.dietary_flags, daily_routine: form.daily_routine, language_primary: form.language_primary,
        });
      }
      if (form.hobbies.length || form.life_history) {
        await residentsApi.updateLifestyle(resident.id, {
          hobbies: form.hobbies, personality_traits: form.personality_traits, life_history: form.life_history,
        });
      }
      navigate(`/admin/residents/${resident.id}`);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to create resident.');
    }
    setSaving(false);
  };

  const TagField = ({ label, field }: { label: string; field: string }) => (
    <Box sx={{ mb: 2 }}>
      <Typography sx={{ fontSize: 13, fontWeight: 600, mb: 0.5, color: 'text.secondary' }}>{label}</Typography>
      <Box sx={{ display: 'flex', gap: 0.5, flexWrap: 'wrap', mb: 1 }}>
        {((form as any)[field] || []).map((t: string, i: number) => (
          <Chip key={i} label={t} size="small" onDelete={() => removeTag(field, i)} sx={{ fontSize: 12 }} />
        ))}
      </Box>
      <Box sx={{ display: 'flex', gap: 1 }}>
        <TextField size="small" placeholder={`Add ${label.toLowerCase()}...`} value={tagInput}
          onChange={(e) => setTagInput(e.target.value)}
          onKeyDown={(e) => { if (e.key === 'Enter') { e.preventDefault(); addTag(field); } }}
          sx={{ flex: 1 }} />
        <VoiceInput onTranscript={(t) => { updateField(field, [...(form as any)[field], t]); }} size="small" />
      </Box>
    </Box>
  );

  return (
    <Box sx={{ animation: 'fadeIn 0.3s ease-out' }}>
      <Box sx={{ display: 'flex', alignItems: 'center', gap: 2, mb: 4 }}>
        <Button startIcon={<ArrowBack />} onClick={() => navigate('/admin/residents')} sx={{ color: 'text.secondary' }}>Back</Button>
        <Box sx={{ flex: 1 }}>
          <Typography variant="h3" sx={{ fontWeight: 800 }}>New Resident</Typography>
        </Box>
        <Button variant="contained" startIcon={<Save />} onClick={handleSave} disabled={saving}
          sx={{ px: 4, borderRadius: '10px', background: 'linear-gradient(135deg, #00A76F 0%, #007B55 100%)' }}>
          {saving ? 'Saving...' : 'Save Resident'}
        </Button>
      </Box>

      {error && <Alert severity="error" sx={{ mb: 3, borderRadius: '8px' }}>{error}</Alert>}

      <Card sx={{ borderRadius: '16px' }}>
        <Tabs value={tab} onChange={(_, v) => setTab(v)}
          sx={{ px: 3, pt: 1, '& .MuiTab-root': { fontWeight: 600, textTransform: 'none' }, '& .Mui-selected': { color: '#00A76F' }, '& .MuiTabs-indicator': { backgroundColor: '#00A76F' } }}>
          <Tab label="Personal" /><Tab label="Medical" /><Tab label="Preferences" /><Tab label="Lifestyle" />
        </Tabs>
        <Divider />
        <CardContent sx={{ p: 3 }}>
          {tab === 0 && (
            <Grid container spacing={2}>
              <Grid item xs={6}><TextField label="First Name *" fullWidth value={form.first_name} onChange={(e) => updateField('first_name', e.target.value)} /></Grid>
              <Grid item xs={6}><TextField label="Last Name *" fullWidth value={form.last_name} onChange={(e) => updateField('last_name', e.target.value)} /></Grid>
              <Grid item xs={6}><TextField label="Date of Birth *" type="date" fullWidth value={form.dob} onChange={(e) => updateField('dob', e.target.value)} InputLabelProps={{ shrink: true }} /></Grid>
              <Grid item xs={6}><TextField label="Gender" select fullWidth value={form.gender} onChange={(e) => updateField('gender', e.target.value)}>
                <MenuItem value="male">Male</MenuItem><MenuItem value="female">Female</MenuItem>
                <MenuItem value="other">Other</MenuItem><MenuItem value="prefer_not_to_say">Prefer not to say</MenuItem>
              </TextField></Grid>
              <Grid item xs={6}><TextField label="Room Number" fullWidth value={form.room_number} onChange={(e) => updateField('room_number', e.target.value)} /></Grid>
              <Grid item xs={6}><TextField label="Emergency Contact" fullWidth value={form.emergency_contact_name} onChange={(e) => updateField('emergency_contact_name', e.target.value)} /></Grid>
              <Grid item xs={6}><TextField label="Emergency Phone" fullWidth value={form.emergency_contact_phone} onChange={(e) => updateField('emergency_contact_phone', e.target.value)} /></Grid>
            </Grid>
          )}

          {tab === 1 && (
            <Box>
              <TagField label="Medical Conditions" field="conditions" />
              <Grid container spacing={2} sx={{ mb: 2 }}>
                <Grid item xs={6}><TextField label="GP Name" fullWidth value={form.gp_name} onChange={(e) => updateField('gp_name', e.target.value)} /></Grid>
                <Grid item xs={6}><TextField label="GP Phone" fullWidth value={form.gp_phone} onChange={(e) => updateField('gp_phone', e.target.value)} /></Grid>
              </Grid>
              <Box sx={{ display: 'flex', gap: 1, alignItems: 'flex-start' }}>
                <TextField label="Care Instructions" multiline rows={3} fullWidth value={form.care_instructions}
                  onChange={(e) => updateField('care_instructions', e.target.value)} />
                <VoiceInput onTranscript={(t) => updateField('care_instructions', form.care_instructions + ' ' + t)} />
              </Box>
            </Box>
          )}

          {tab === 2 && (
            <Box>
              <TagField label="Food Likes" field="food_likes" />
              <TagField label="Food Dislikes" field="food_dislikes" />
              <TagField label="Dietary Flags" field="dietary_flags" />
              <Box sx={{ display: 'flex', gap: 1, alignItems: 'flex-start', mb: 2 }}>
                <TextField label="Daily Routine" multiline rows={3} fullWidth value={form.daily_routine}
                  onChange={(e) => updateField('daily_routine', e.target.value)} />
                <VoiceInput onTranscript={(t) => updateField('daily_routine', form.daily_routine + ' ' + t)} />
              </Box>
              <TextField label="Primary Language" fullWidth value={form.language_primary}
                onChange={(e) => updateField('language_primary', e.target.value)} />
            </Box>
          )}

          {tab === 3 && (
            <Box>
              <TagField label="Hobbies" field="hobbies" />
              <TagField label="Personality Traits" field="personality_traits" />
              <Box sx={{ display: 'flex', gap: 1, alignItems: 'flex-start' }}>
                <TextField label="Life History" multiline rows={4} fullWidth value={form.life_history}
                  onChange={(e) => updateField('life_history', e.target.value)} />
                <VoiceInput onTranscript={(t) => updateField('life_history', form.life_history + ' ' + t)} />
              </Box>
            </Box>
          )}
        </CardContent>
      </Card>
    </Box>
  );
}
