/**
 * Staff Management — caregiver list, invite, deactivate.
 */
import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import {
  Box, Typography, Card, Table, TableBody, TableCell, TableContainer,
  TableHead, TableRow, Button, Chip, Avatar, Dialog, DialogTitle,
  DialogContent, DialogActions, TextField, alpha, Alert,
} from '@mui/material';
import { PersonAdd, Block, FiberManualRecord } from '@mui/icons-material';
import { authApi, trackingApi } from '../../api/client';
import api from '../../api/client';

export default function StaffManagement() {
  const queryClient = useQueryClient();
  const [inviteOpen, setInviteOpen] = useState(false);
  const [inviteForm, setInviteForm] = useState({ email: '', first_name: '', last_name: '' });
  const [inviteError, setInviteError] = useState('');

  const { data: liveData } = useQuery({
    queryKey: ['tracking-live'], queryFn: () => trackingApi.getLive().then((r) => r.data),
    refetchInterval: 15000,
  });

  const { data: staffData } = useQuery({
    queryKey: ['staff-list'],
    queryFn: () => api.get('/residents', { params: { page_size: 1 } }).then(() =>
      api.get('/tracking/report', { params: { format: 'json' } }).then((r) => r.data)
    ),
  });

  const sendInvite = async () => {
    setInviteError('');
    try {
      await authApi.invite(inviteForm);
      setInviteOpen(false);
      setInviteForm({ email: '', first_name: '', last_name: '' });
      queryClient.invalidateQueries({ queryKey: ['staff-list'] });
    } catch (err: any) {
      setInviteError(err.response?.data?.detail || 'Failed to send invite.');
    }
  };

  const onlineMap = new Set((liveData?.caregivers || []).map((c: any) => c.user_id));

  return (
    <Box sx={{ animation: 'fadeIn 0.3s ease-out' }}>
      <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 4 }}>
        <Box>
          <Typography variant="h3" sx={{ fontWeight: 800 }}>Staff</Typography>
          <Typography sx={{ color: 'text.secondary' }}>{liveData?.online_count || 0} currently online</Typography>
        </Box>
        <Button variant="contained" startIcon={<PersonAdd />} onClick={() => setInviteOpen(true)}
          sx={{ borderRadius: '10px', px: 3, background: 'linear-gradient(135deg, #00A76F 0%, #007B55 100%)' }}>
          Invite Caregiver
        </Button>
      </Box>

      <Card sx={{ borderRadius: '16px' }}>
        <TableContainer>
          <Table>
            <TableHead>
              <TableRow>
                <TableCell>Caregiver</TableCell>
                <TableCell>Status</TableCell>
                <TableCell>Today's Activity</TableCell>
                <TableCell>Last Login</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {(liveData?.caregivers || []).map((c: any) => (
                <TableRow key={c.user_id}>
                  <TableCell>
                    <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5 }}>
                      <Avatar sx={{ width: 36, height: 36, bgcolor: alpha('#00A76F', 0.12), color: '#00A76F', fontSize: 13 }}>
                        {c.name?.[0]}
                      </Avatar>
                      <Box>
                        <Typography sx={{ fontWeight: 600, fontSize: 14 }}>{c.name}</Typography>
                        <Typography sx={{ fontSize: 12, color: 'text.secondary' }}>{c.email}</Typography>
                      </Box>
                    </Box>
                  </TableCell>
                  <TableCell>
                    <Chip icon={<FiberManualRecord sx={{ fontSize: '8px !important' }} />} label="Online"
                      size="small" sx={{ bgcolor: alpha('#22C55E', 0.12), color: '#118D57', fontWeight: 600 }} />
                  </TableCell>
                  <TableCell>
                    <Typography sx={{ fontSize: 13 }}>
                      {c.today_stats.residents_served} residents • {c.today_stats.notes_added} notes • {c.today_stats.ai_queries} AI queries
                    </Typography>
                  </TableCell>
                  <TableCell>{c.login_time ? new Date(c.login_time).toLocaleTimeString() : '-'}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </TableContainer>
      </Card>

      {/* Invite Dialog */}
      <Dialog open={inviteOpen} onClose={() => setInviteOpen(false)} maxWidth="sm" fullWidth PaperProps={{ sx: { borderRadius: '16px' } }}>
        <DialogTitle sx={{ fontWeight: 700 }}>Invite Caregiver</DialogTitle>
        <DialogContent>
          {inviteError && <Alert severity="error" sx={{ mb: 2 }}>{inviteError}</Alert>}
          <TextField label="Email *" fullWidth type="email" sx={{ mb: 2, mt: 1 }}
            value={inviteForm.email} onChange={(e) => setInviteForm({ ...inviteForm, email: e.target.value })} />
          <Box sx={{ display: 'flex', gap: 2 }}>
            <TextField label="First Name" fullWidth value={inviteForm.first_name}
              onChange={(e) => setInviteForm({ ...inviteForm, first_name: e.target.value })} />
            <TextField label="Last Name" fullWidth value={inviteForm.last_name}
              onChange={(e) => setInviteForm({ ...inviteForm, last_name: e.target.value })} />
          </Box>
        </DialogContent>
        <DialogActions sx={{ p: 3 }}>
          <Button onClick={() => setInviteOpen(false)} sx={{ color: 'text.secondary' }}>Cancel</Button>
          <Button variant="contained" onClick={sendInvite} disabled={!inviteForm.email}
            sx={{ borderRadius: '8px', background: 'linear-gradient(135deg, #00A76F, #007B55)' }}>
            Send Invite
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
}
