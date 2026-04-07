/**
 * Real-Time Caregiver Tracking — live + historical views.
 */
import { useQuery } from '@tanstack/react-query';
import {
  Box, Typography, Card, CardContent, Grid, Avatar, Chip, Button,
  Table, TableBody, TableCell, TableContainer, TableHead, TableRow, alpha,
} from '@mui/material';
import { FiberManualRecord, Download, Timeline as TimelineIcon } from '@mui/icons-material';
import { trackingApi } from '../../api/client';

export default function Tracking() {
  const { data: liveData } = useQuery({
    queryKey: ['tracking-live'],
    queryFn: () => trackingApi.getLive().then((r) => r.data),
    refetchInterval: 10000,
  });

  const handleExportCSV = async () => {
    const blob = await trackingApi.getReportCSV().then((r) => r.data);
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'caregiver_report.csv';
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <Box sx={{ animation: 'fadeIn 0.3s ease-out' }}>
      <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 4 }}>
        <Box>
          <Typography variant="h3" sx={{ fontWeight: 800 }}>Caregiver Tracking</Typography>
          <Typography sx={{ color: 'text.secondary' }}>
            {liveData?.online_count || 0} caregivers online now
          </Typography>
        </Box>
        <Button variant="outlined" startIcon={<Download />} onClick={handleExportCSV}
          sx={{ borderRadius: '10px', borderColor: '#00A76F', color: '#00A76F' }}>
          Export CSV
        </Button>
      </Box>

      {/* Live Grid */}
      <Grid container spacing={3} sx={{ mb: 4 }}>
        {(liveData?.caregivers || []).map((c: any) => (
          <Grid item xs={12} sm={6} md={4} key={c.user_id}>
            <Card sx={{ borderRadius: '16px', border: '1px solid', borderColor: alpha('#22C55E', 0.3) }}>
              <CardContent sx={{ p: 3 }}>
                <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5, mb: 2 }}>
                  <Avatar sx={{ bgcolor: alpha('#00A76F', 0.12), color: '#00A76F' }}>{c.name?.[0]}</Avatar>
                  <Box>
                    <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5 }}>
                      <FiberManualRecord sx={{ fontSize: 8, color: '#22C55E' }} />
                      <Typography sx={{ fontWeight: 700, fontSize: 15 }}>{c.name}</Typography>
                    </Box>
                    <Typography sx={{ fontSize: 12, color: 'text.secondary' }}>{c.email}</Typography>
                  </Box>
                </Box>

                {c.current_resident && (
                  <Chip label={`Viewing: ${c.current_resident.name}`} size="small"
                    sx={{ mb: 1.5, bgcolor: alpha('#00B8D9', 0.08), color: '#006C9C', fontWeight: 600, fontSize: 11 }} />
                )}

                <Box sx={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: 1, textAlign: 'center' }}>
                  <Box sx={{ p: 1, borderRadius: '8px', bgcolor: alpha('#00A76F', 0.04) }}>
                    <Typography sx={{ fontWeight: 800, fontSize: 20, color: '#00A76F' }}>{c.today_stats.residents_served}</Typography>
                    <Typography sx={{ fontSize: 10, color: 'text.secondary' }}>Residents</Typography>
                  </Box>
                  <Box sx={{ p: 1, borderRadius: '8px', bgcolor: alpha('#8E33FF', 0.04) }}>
                    <Typography sx={{ fontWeight: 800, fontSize: 20, color: '#8E33FF' }}>{c.today_stats.notes_added}</Typography>
                    <Typography sx={{ fontSize: 10, color: 'text.secondary' }}>Notes</Typography>
                  </Box>
                  <Box sx={{ p: 1, borderRadius: '8px', bgcolor: alpha('#00B8D9', 0.04) }}>
                    <Typography sx={{ fontWeight: 800, fontSize: 20, color: '#00B8D9' }}>{c.today_stats.ai_queries}</Typography>
                    <Typography sx={{ fontSize: 10, color: 'text.secondary' }}>AI Queries</Typography>
                  </Box>
                </Box>
              </CardContent>
            </Card>
          </Grid>
        ))}
      </Grid>
    </Box>
  );
}
