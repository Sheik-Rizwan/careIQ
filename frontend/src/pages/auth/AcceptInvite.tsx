/**
 * AcceptInvite — Caregiver sets password to join care home.
 */
import { useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { Box, Card, TextField, Button, Typography, Alert, CircularProgress, alpha } from '@mui/material';
import { authApi } from '../../api/client';
import { useAuthStore } from '../../store/authStore';

export default function AcceptInvite() {
  const { token } = useParams<{ token: string }>();
  const navigate = useNavigate();
  const { setAuth } = useAuthStore();
  const [form, setForm] = useState({ first_name: '', last_name: '', password: '' });
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!token) return;
    setLoading(true);
    setError('');
    try {
      const { data } = await authApi.acceptInvite({ invite_token: token, ...form });
      setAuth(data.access_token, data.refresh_token, data.user);
      navigate('/caregiver/dashboard');
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to accept invitation.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <Box sx={{ minHeight: '100vh', display: 'flex', alignItems: 'center', justifyContent: 'center', bgcolor: '#F9FAFB', p: 3 }}>
      <Card sx={{ maxWidth: 440, width: '100%', p: 5, borderRadius: '24px', boxShadow: '0 24px 48px -8px rgba(145,158,171,0.12)' }}>
        <Box sx={{ textAlign: 'center', mb: 4 }}>
          <Box sx={{ width: 56, height: 56, borderRadius: '16px', mx: 'auto', mb: 2, background: 'linear-gradient(135deg, #00A76F 0%, #5BE49B 100%)', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
            <Typography sx={{ color: '#fff', fontWeight: 800, fontSize: 24 }}>C</Typography>
          </Box>
          <Typography variant="h4">Join CareIQ</Typography>
          <Typography sx={{ color: 'text.secondary', mt: 1 }}>Set up your caregiver account</Typography>
        </Box>

        {error && <Alert severity="error" sx={{ mb: 3, borderRadius: '8px' }}>{error}</Alert>}

        <form onSubmit={handleSubmit}>
          <Box sx={{ display: 'flex', gap: 2, mb: 2 }}>
            <TextField label="First Name" fullWidth required value={form.first_name}
              onChange={(e) => setForm({ ...form, first_name: e.target.value })} />
            <TextField label="Last Name" fullWidth required value={form.last_name}
              onChange={(e) => setForm({ ...form, last_name: e.target.value })} />
          </Box>
          <TextField label="Password (min 8 characters)" type="password" fullWidth required sx={{ mb: 3 }}
            value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} />
          <Button type="submit" fullWidth variant="contained" size="large" disabled={loading || form.password.length < 8}
            sx={{ py: 1.5, borderRadius: '10px', background: 'linear-gradient(135deg, #00A76F 0%, #007B55 100%)' }}>
            {loading ? <CircularProgress size={24} sx={{ color: '#fff' }} /> : 'Accept & Join'}
          </Button>
        </form>
      </Card>
    </Box>
  );
}
