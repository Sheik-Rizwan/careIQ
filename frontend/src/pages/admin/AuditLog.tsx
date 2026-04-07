/**
 * Audit Log Viewer — filterable, immutable log table.
 */
import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import {
  Box, Typography, Card, Table, TableBody, TableCell, TableContainer,
  TableHead, TableRow, TextField, Chip, Pagination, alpha, InputAdornment,
} from '@mui/material';
import { Search, Security } from '@mui/icons-material';
import { auditApi } from '../../api/client';

export default function AuditLog() {
  const [filters, setFilters] = useState({ action_type: '', entity_type: '', page: 1 });

  const { data } = useQuery({
    queryKey: ['audit-logs', filters],
    queryFn: () => auditApi.list({ ...filters, page_size: 30 }).then((r) => r.data),
  });

  return (
    <Box sx={{ animation: 'fadeIn 0.3s ease-out' }}>
      <Box sx={{ display: 'flex', alignItems: 'center', gap: 2, mb: 4 }}>
        <Security sx={{ fontSize: 32, color: '#00A76F' }} />
        <Box>
          <Typography variant="h3" sx={{ fontWeight: 800 }}>Audit Logs</Typography>
          <Typography sx={{ color: 'text.secondary' }}>Immutable activity trail — {data?.total || 0} events</Typography>
        </Box>
      </Box>

      <Card sx={{ mb: 3, borderRadius: '16px', p: 2, display: 'flex', gap: 2 }}>
        <TextField size="small" placeholder="Filter by action..." value={filters.action_type}
          onChange={(e) => setFilters({ ...filters, action_type: e.target.value, page: 1 })}
          sx={{ flex: 1 }} InputProps={{ startAdornment: <InputAdornment position="start"><Search sx={{ color: '#919EAB' }} /></InputAdornment> }} />
        <TextField size="small" placeholder="Entity type..." value={filters.entity_type}
          onChange={(e) => setFilters({ ...filters, entity_type: e.target.value, page: 1 })} sx={{ width: 200 }} />
      </Card>

      <Card sx={{ borderRadius: '16px' }}>
        <TableContainer>
          <Table size="small">
            <TableHead>
              <TableRow>
                <TableCell>Timestamp</TableCell><TableCell>User</TableCell><TableCell>Action</TableCell>
                <TableCell>Entity</TableCell><TableCell>IP</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {(data?.logs || []).map((log: any) => (
                <TableRow key={log.id} hover>
                  <TableCell sx={{ fontSize: 12 }}>{new Date(log.created_at).toLocaleString()}</TableCell>
                  <TableCell sx={{ fontSize: 13 }}>{log.user_name || 'System'}</TableCell>
                  <TableCell>
                    <Chip label={log.action_type.replace(/_/g, ' ')} size="small"
                      sx={{ fontSize: 10, fontWeight: 600, bgcolor: alpha('#00B8D9', 0.08), color: '#006C9C' }} />
                  </TableCell>
                  <TableCell sx={{ fontSize: 13 }}>{log.entity_type}{log.entity_id ? `:${log.entity_id.slice(0, 8)}` : ''}</TableCell>
                  <TableCell sx={{ fontSize: 12, color: 'text.secondary' }}>{log.ip_address || '-'}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </TableContainer>
        {data && data.total > 30 && (
          <Box sx={{ p: 2, display: 'flex', justifyContent: 'center' }}>
            <Pagination count={Math.ceil(data.total / 30)} page={filters.page}
              onChange={(_, p) => setFilters({ ...filters, page: p })} color="primary" shape="rounded" />
          </Box>
        )}
      </Card>
    </Box>
  );
}
