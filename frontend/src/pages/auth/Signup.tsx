/**
 * Signup Page — 3-step wizard: Organization → Admin Details → Confirmation.
 */
import { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import {
  Box, Card, TextField, Button, Typography, Stepper, Step, StepLabel,
  Alert, alpha, CircularProgress, InputAdornment, IconButton,
} from '@mui/material';
import { Business, Person, Email, Lock, Visibility, VisibilityOff, CheckCircle } from '@mui/icons-material';
import { authApi } from '../../api/client';
import { useAuthStore } from '../../store/authStore';

const steps = ['Organization', 'Admin Details', 'Confirm'];

export default function Signup() {
  const navigate = useNavigate();
  const { setAuth } = useAuthStore();
  const [activeStep, setActiveStep] = useState(0);
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const [form, setForm] = useState({
    care_home_name: '', admin_first_name: '', admin_last_name: '',
    email: '', password: '',
  });

  const updateForm = (field: string, value: string) => {
    setForm((prev) => ({ ...prev, [field]: value }));
    setError('');
  };

  const handleNext = () => setActiveStep((s) => Math.min(s + 1, 2));
  const handleBack = () => setActiveStep((s) => Math.max(s - 1, 0));

  const handleSubmit = async () => {
    setError('');
    setLoading(true);
    try {
      const { data } = await authApi.register(form);
      setAuth(data.access_token, data.refresh_token, data.user);
      setActiveStep(2);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Registration failed.');
      setLoading(false);
    }
  };

  const canProceedStep0 = form.care_home_name.length >= 2;
  const canProceedStep1 = form.admin_first_name && form.admin_last_name && form.email && form.password.length >= 8;

  return (
    <Box sx={{ minHeight: '100vh', display: 'flex', alignItems: 'center', justifyContent: 'center', bgcolor: '#F9FAFB', p: 3 }}>
      <Card sx={{ maxWidth: 560, w: '100%', p: 5, borderRadius: '24px', boxShadow: '0 24px 48px -8px rgba(145,158,171,0.12)' }}>
        <Box sx={{ textAlign: 'center', mb: 4 }}>
          <Box sx={{
            width: 56, height: 56, borderRadius: '16px', mx: 'auto', mb: 2,
            background: 'linear-gradient(135deg, #00A76F 0%, #5BE49B 100%)',
            display: 'flex', alignItems: 'center', justifyContent: 'center',
          }}>
            <Typography sx={{ color: '#fff', fontWeight: 800, fontSize: 24 }}>C</Typography>
          </Box>
          <Typography variant="h4">Create your account</Typography>
          <Typography sx={{ color: 'text.secondary', mt: 0.5 }}>
            Already have an account?{' '}
            <Typography component={Link} to="/login" sx={{ color: '#00A76F', fontWeight: 600, textDecoration: 'none' }}>Sign in</Typography>
          </Typography>
        </Box>

        <Stepper activeStep={activeStep} sx={{ mb: 4 }}>
          {steps.map((label) => (
            <Step key={label}>
              <StepLabel sx={{
                '& .MuiStepLabel-label': { fontSize: 13, fontWeight: 600 },
                '& .MuiStepIcon-root.Mui-active': { color: '#00A76F' },
                '& .MuiStepIcon-root.Mui-completed': { color: '#00A76F' },
              }}>{label}</StepLabel>
            </Step>
          ))}
        </Stepper>

        {error && <Alert severity="error" sx={{ mb: 3, borderRadius: '8px' }}>{error}</Alert>}

        {activeStep === 0 && (
          <Box>
            <TextField
              id="signup-org-name"
              label="Care Home Name"
              fullWidth value={form.care_home_name}
              onChange={(e) => updateForm('care_home_name', e.target.value)}
              sx={{ mb: 3 }}
              InputProps={{ startAdornment: <InputAdornment position="start"><Business sx={{ color: '#919EAB' }} /></InputAdornment> }}
            />
            <Button fullWidth variant="contained" size="large" disabled={!canProceedStep0} onClick={handleNext}
              sx={{ py: 1.5, borderRadius: '10px', background: 'linear-gradient(135deg, #00A76F 0%, #007B55 100%)' }}>
              Continue
            </Button>
          </Box>
        )}

        {activeStep === 1 && (
          <Box>
            <Box sx={{ display: 'flex', gap: 2, mb: 2 }}>
              <TextField id="signup-first-name" label="First Name" fullWidth value={form.admin_first_name}
                onChange={(e) => updateForm('admin_first_name', e.target.value)}
                InputProps={{ startAdornment: <InputAdornment position="start"><Person sx={{ color: '#919EAB' }} /></InputAdornment> }} />
              <TextField id="signup-last-name" label="Last Name" fullWidth value={form.admin_last_name}
                onChange={(e) => updateForm('admin_last_name', e.target.value)} />
            </Box>
            <TextField id="signup-email" label="Email" type="email" fullWidth value={form.email}
              onChange={(e) => updateForm('email', e.target.value)} sx={{ mb: 2 }}
              InputProps={{ startAdornment: <InputAdornment position="start"><Email sx={{ color: '#919EAB' }} /></InputAdornment> }} />
            <TextField id="signup-password" label="Password (min 8 characters)" type={showPassword ? 'text' : 'password'}
              fullWidth value={form.password} onChange={(e) => updateForm('password', e.target.value)} sx={{ mb: 3 }}
              InputProps={{
                startAdornment: <InputAdornment position="start"><Lock sx={{ color: '#919EAB' }} /></InputAdornment>,
                endAdornment: <InputAdornment position="end">
                  <IconButton onClick={() => setShowPassword(!showPassword)} size="small">{showPassword ? <VisibilityOff /> : <Visibility />}</IconButton>
                </InputAdornment>,
              }} />
            <Box sx={{ display: 'flex', gap: 2 }}>
              <Button fullWidth variant="outlined" onClick={handleBack} sx={{ py: 1.5, borderRadius: '10px' }}>Back</Button>
              <Button fullWidth variant="contained" size="large" disabled={!canProceedStep1 || loading} onClick={handleSubmit}
                sx={{ py: 1.5, borderRadius: '10px', background: 'linear-gradient(135deg, #00A76F 0%, #007B55 100%)' }}>
                {loading ? <CircularProgress size={24} sx={{ color: '#fff' }} /> : 'Create Account'}
              </Button>
            </Box>
          </Box>
        )}

        {activeStep === 2 && (
          <Box sx={{ textAlign: 'center', py: 4 }}>
            <CheckCircle sx={{ fontSize: 64, color: '#22C55E', mb: 2 }} />
            <Typography variant="h5" sx={{ mb: 1 }}>Account Created!</Typography>
            <Typography sx={{ color: 'text.secondary', mb: 4 }}>
              We've sent a verification email. You can start setting up your care home now.
            </Typography>
            <Button variant="contained" size="large" onClick={() => navigate('/admin/dashboard')}
              sx={{ px: 6, py: 1.5, borderRadius: '10px', background: 'linear-gradient(135deg, #00A76F 0%, #007B55 100%)' }}>
              Go to Dashboard
            </Button>
          </Box>
        )}
      </Card>
    </Box>
  );
}
