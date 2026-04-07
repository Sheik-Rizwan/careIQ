/**
 * Login Page — split layout with dark branding panel and form.
 */
import { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import {
  Box, Card, TextField, Button, Typography, Alert,
  InputAdornment, IconButton, alpha, CircularProgress,
} from '@mui/material';
import { Visibility, VisibilityOff, Email, Lock } from '@mui/icons-material';
import { authApi } from '../../api/client';
import { useAuthStore } from '../../store/authStore';

export default function Login() {
  const navigate = useNavigate();
  const { setAuth } = useAuthStore();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setLoading(true);

    try {
      const { data } = await authApi.login({ email, password });
      setAuth(data.access_token, data.refresh_token, data.user);
      const dest = data.user.role === 'caregiver' ? '/caregiver/dashboard' : '/admin/dashboard';
      navigate(dest);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Login failed. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <Box sx={{ display: 'flex', minHeight: '100vh' }}>
      {/* Left — Branding Panel */}
      <Box
        sx={{
          flex: 1,
          background: 'linear-gradient(135deg, #1C252E 0%, #141A21 60%, #0a1015 100%)',
          display: { xs: 'none', md: 'flex' },
          flexDirection: 'column',
          justifyContent: 'center',
          alignItems: 'center',
          p: 6,
          position: 'relative',
          overflow: 'hidden',
        }}
      >
        {/* Decorative circles */}
        <Box sx={{
          position: 'absolute', top: -100, left: -100,
          width: 400, height: 400, borderRadius: '50%',
          background: alpha('#00A76F', 0.05),
        }} />
        <Box sx={{
          position: 'absolute', bottom: -150, right: -150,
          width: 500, height: 500, borderRadius: '50%',
          background: alpha('#00A76F', 0.03),
        }} />

        <Box sx={{ position: 'relative', textAlign: 'center', maxWidth: 480 }}>
          <Box
            sx={{
              width: 80, height: 80, borderRadius: '24px',
              background: 'linear-gradient(135deg, #00A76F 0%, #5BE49B 100%)',
              display: 'flex', alignItems: 'center', justifyContent: 'center',
              mx: 'auto', mb: 4, boxShadow: '0 8px 32px rgba(0, 167, 111, 0.4)',
            }}
          >
            <Typography sx={{ color: '#fff', fontWeight: 800, fontSize: 36 }}>C</Typography>
          </Box>
          <Typography sx={{ color: '#fff', fontWeight: 800, fontSize: 40, mb: 2, lineHeight: 1.2 }}>
            Welcome to CareIQ
          </Typography>
          <Typography sx={{ color: '#919EAB', fontSize: 18, lineHeight: 1.6 }}>
            Intelligent elderly care management.
            Empowering caregivers with AI-driven insights.
          </Typography>

          <Box sx={{ mt: 6, display: 'flex', gap: 3, justifyContent: 'center' }}>
            {[
              { num: '500+', label: 'Care Homes' },
              { num: '10K+', label: 'Residents' },
              { num: '99.9%', label: 'Uptime' },
            ].map((stat) => (
              <Box key={stat.label}>
                <Typography sx={{ color: '#00A76F', fontWeight: 800, fontSize: 24 }}>{stat.num}</Typography>
                <Typography sx={{ color: '#637381', fontSize: 12 }}>{stat.label}</Typography>
              </Box>
            ))}
          </Box>
        </Box>
      </Box>

      {/* Right — Login Form */}
      <Box
        sx={{
          flex: 1,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          p: 4,
          bgcolor: '#F9FAFB',
        }}
      >
        <Card
          sx={{
            width: '100%', maxWidth: 420, p: 5,
            borderRadius: '24px',
            boxShadow: '0 0 2px rgba(145,158,171,0.2), 0 24px 48px -8px rgba(145,158,171,0.12)',
          }}
        >
          <Typography variant="h4" sx={{ mb: 1 }}>Sign In</Typography>
          <Typography sx={{ color: 'text.secondary', mb: 4 }}>
            Don't have an account?{' '}
            <Typography
              component={Link}
              to="/signup"
              sx={{ color: '#00A76F', fontWeight: 600, textDecoration: 'none', '&:hover': { textDecoration: 'underline' } }}
            >
              Get started
            </Typography>
          </Typography>

          {error && <Alert severity="error" sx={{ mb: 3, borderRadius: '8px' }}>{error}</Alert>}

          <form onSubmit={handleLogin}>
            <TextField
              id="login-email"
              label="Email address"
              type="email"
              fullWidth
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
              sx={{ mb: 3 }}
              InputProps={{
                startAdornment: (
                  <InputAdornment position="start"><Email sx={{ color: '#919EAB' }} /></InputAdornment>
                ),
              }}
            />

            <TextField
              id="login-password"
              label="Password"
              type={showPassword ? 'text' : 'password'}
              fullWidth
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
              sx={{ mb: 4 }}
              InputProps={{
                startAdornment: (
                  <InputAdornment position="start"><Lock sx={{ color: '#919EAB' }} /></InputAdornment>
                ),
                endAdornment: (
                  <InputAdornment position="end">
                    <IconButton onClick={() => setShowPassword(!showPassword)} edge="end" size="small">
                      {showPassword ? <VisibilityOff /> : <Visibility />}
                    </IconButton>
                  </InputAdornment>
                ),
              }}
            />

            <Button
              id="login-submit"
              type="submit"
              fullWidth
              variant="contained"
              size="large"
              disabled={loading}
              sx={{
                py: 1.5,
                fontSize: 16,
                fontWeight: 700,
                borderRadius: '10px',
                background: 'linear-gradient(135deg, #00A76F 0%, #007B55 100%)',
              }}
            >
              {loading ? <CircularProgress size={24} sx={{ color: '#fff' }} /> : 'Sign In'}
            </Button>
          </form>
        </Card>
      </Box>
    </Box>
  );
}
