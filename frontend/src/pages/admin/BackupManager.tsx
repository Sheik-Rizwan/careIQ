/**
 * Backup Manager — backup status, download, and manual trigger.
 */
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import {
  Box, Typography, Card, CardContent, Button, Table, TableBody,
  TableCell, TableContainer, TableHead, TableRow, Chip, alpha,
} from '@mui/material';
import { Backup, Download, PlayArrow } from '@mui/icons-material';
import { backupsApi } from '../../api/client';

export default function BackupManager() {
  const queryClient = useQueryClient();

  const { data } = useQuery({
    queryKey: ['backups'], queryFn: () => backupsApi.list().then((r) => r.data),
  });

  const triggerMutation = useMutation({
    mutationFn: () => backupsApi.trigger().then((r) => r.data),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['backups'] }),
  });

  const handleDownload = async (id: string) => {
    const blob = await backupsApi.download(id).then((r) => r.data);
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url; a.download = `backup_${id}.sqlite`; a.click();
    URL.revokeObjectURL(url);
  };

  const statusColor: Record<string, string> = {
    completed: '#22C55E', failed: '#FF5630', in_progress: '#FFAB00', pending: '#919EAB',
  };

  return (
    <Box sx={{ animation: 'fadeIn 0.3s ease-out' }}>
      <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 4 }}>
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
          <Backup sx={{ fontSize: 32, color: '#00A76F' }} />
          <Box>
            <Typography variant="h3" sx={{ fontWeight: 800 }}>Backups</Typography>
            <Typography sx={{ color: 'text.secondary' }}>{data?.backups?.length || 0} backups recorded</Typography>
          </Box>
        </Box>
        <Button variant="contained" startIcon={<PlayArrow />}
          onClick={() => triggerMutation.mutate()} disabled={triggerMutation.isPending}
          sx={{ borderRadius: '10px', background: 'linear-gradient(135deg, #00A76F, #007B55)' }}>
          {triggerMutation.isPending ? 'Triggering...' : 'Manual Backup'}
        </Button>
      </Box>

      <Card sx={{ borderRadius: '16px' }}>
        <TableContainer>
          <Table>
            <TableHead>
              <TableRow>
                <TableCell>Date</TableCell><TableCell>Type</TableCell><TableCell>Size</TableCell>
                <TableCell>Status</TableCell><TableCell align="right">Actions</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {(data?.backups || []).map((b: any) => (
                <TableRow key={b.id}>
                  <TableCell sx={{ fontSize: 13 }}>{new Date(b.created_at).toLocaleString()}</TableCell>
                  <TableCell><Chip label={b.backup_type} size="small" variant="outlined" sx={{ fontSize: 11 }} /></TableCell>
                  <TableCell>{b.size_mb} MB</TableCell>
                  <TableCell>
                    <Chip label={b.status} size="small"
                      sx={{ fontWeight: 600, fontSize: 11, bgcolor: alpha(statusColor[b.status] || '#919EAB', 0.12), color: statusColor[b.status] }} />
                  </TableCell>
                  <TableCell align="right">
                    {b.backup_type === 'sqlite' && b.status === 'completed' && (
                      <Button size="small" startIcon={<Download />} onClick={() => handleDownload(b.id)}
                        sx={{ fontSize: 12, color: '#00A76F' }}>Download</Button>
                    )}
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </TableContainer>
      </Card>
    </Box>
  );
}
