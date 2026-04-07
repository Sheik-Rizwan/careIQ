/**
 * Admin Resident List — searchable, filterable table with actions.
 */
import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import {
  Box, Typography, Card, Table, TableBody, TableCell, TableContainer,
  TableHead, TableRow, TextField, Button, Chip, Avatar, InputAdornment,
  IconButton, Pagination, alpha, Select, MenuItem, FormControl, InputLabel,
} from '@mui/material';
import { Search, Add, Visibility } from '@mui/icons-material';
import { residentsApi } from '../../api/client';

export default function ResidentList() {
  const navigate = useNavigate();
  const [search, setSearch] = useState('');
  const [status, setStatus] = useState('');
  const [page, setPage] = useState(1);

  const { data, isLoading } = useQuery({
    queryKey: ['admin-residents', search, status, page],
    queryFn: () => residentsApi.list({ search: search || undefined, status: status || undefined, page, page_size: 20 }).then((r) => r.data),
  });

  return (
    <Box sx={{ animation: 'fadeIn 0.3s ease-out' }}>
      <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 4 }}>
        <Box>
          <Typography variant="h3" sx={{ fontWeight: 800 }}>Residents</Typography>
          <Typography sx={{ color: 'text.secondary' }}>{data?.total || 0} total residents</Typography>
        </Box>
        <Button variant="contained" startIcon={<Add />} onClick={() => navigate('/admin/residents/new')}
          sx={{ borderRadius: '10px', px: 3, background: 'linear-gradient(135deg, #00A76F 0%, #007B55 100%)' }}>
          Add Resident
        </Button>
      </Box>

      {/* Filters */}
      <Card sx={{ mb: 3, borderRadius: '16px', p: 2 }}>
        <Box sx={{ display: 'flex', gap: 2, alignItems: 'center' }}>
          <TextField size="small" placeholder="Search residents..." value={search} onChange={(e) => setSearch(e.target.value)}
            sx={{ flex: 1, '& .MuiOutlinedInput-root': { borderRadius: '10px' } }}
            InputProps={{ startAdornment: <InputAdornment position="start"><Search sx={{ color: '#919EAB' }} /></InputAdornment> }} />
          <FormControl size="small" sx={{ minWidth: 140 }}>
            <InputLabel>Status</InputLabel>
            <Select value={status} onChange={(e) => setStatus(e.target.value)} label="Status" sx={{ borderRadius: '10px' }}>
              <MenuItem value="">All</MenuItem>
              <MenuItem value="active">Active</MenuItem>
              <MenuItem value="archived">Archived</MenuItem>
              <MenuItem value="discharged">Discharged</MenuItem>
            </Select>
          </FormControl>
        </Box>
      </Card>

      {/* Table */}
      <Card sx={{ borderRadius: '16px' }}>
        <TableContainer>
          <Table>
            <TableHead>
              <TableRow>
                <TableCell>Resident</TableCell>
                <TableCell>Room</TableCell>
                <TableCell>Gender</TableCell>
                <TableCell>Status</TableCell>
                <TableCell>Admitted</TableCell>
                <TableCell align="right">Actions</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {(data?.residents || []).map((r: any) => (
                <TableRow key={r.id} hover sx={{ cursor: 'pointer', '&:hover': { bgcolor: alpha('#00A76F', 0.04) } }}
                  onClick={() => navigate(`/admin/residents/${r.id}`)}>
                  <TableCell>
                    <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5 }}>
                      <Avatar sx={{ width: 36, height: 36, background: 'linear-gradient(135deg, #00A76F, #5BE49B)', fontSize: 13, fontWeight: 700 }}>
                        {r.first_name[0]}{r.last_name[0]}
                      </Avatar>
                      <Typography sx={{ fontWeight: 600, fontSize: 14 }}>{r.full_name}</Typography>
                    </Box>
                  </TableCell>
                  <TableCell>{r.room_number || '-'}</TableCell>
                  <TableCell>{r.gender}</TableCell>
                  <TableCell>
                    <Chip label={r.status} size="small"
                      sx={{ fontWeight: 600, fontSize: 11, bgcolor: r.status === 'active' ? alpha('#22C55E', 0.12) : alpha('#919EAB', 0.12), color: r.status === 'active' ? '#118D57' : '#637381' }} />
                  </TableCell>
                  <TableCell>{new Date(r.admitted_at).toLocaleDateString()}</TableCell>
                  <TableCell align="right">
                    <IconButton size="small"><Visibility sx={{ fontSize: 18, color: '#919EAB' }} /></IconButton>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </TableContainer>
        {data && data.total > 20 && (
          <Box sx={{ p: 2, display: 'flex', justifyContent: 'center' }}>
            <Pagination count={Math.ceil(data.total / 20)} page={page} onChange={(_, p) => setPage(p)}
              color="primary" shape="rounded" />
          </Box>
        )}
      </Card>
    </Box>
  );
}
