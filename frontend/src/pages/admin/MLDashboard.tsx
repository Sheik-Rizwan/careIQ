/**
 * ML Dashboard — anomaly flags + coverage scores.
 */
import { useQuery } from '@tanstack/react-query';
import {
  Box, Typography, Card, CardContent, Grid, Chip, LinearProgress,
  Table, TableBody, TableCell, TableContainer, TableHead, TableRow, alpha, Avatar,
} from '@mui/material';
import { Psychology, Warning, CheckCircle } from '@mui/icons-material';
import { mlApi } from '../../api/client';

export default function MLDashboard() {
  const { data: anomalyData } = useQuery({
    queryKey: ['anomalies'], queryFn: () => mlApi.getAnomalies().then((r) => r.data),
  });
  const { data: coverageData } = useQuery({
    queryKey: ['coverage'], queryFn: () => mlApi.getCoverage().then((r) => r.data),
  });

  const gradeColor: Record<string, string> = { A: '#22C55E', B: '#00B8D9', C: '#FFAB00', D: '#FF5630', F: '#FF5630' };

  return (
    <Box sx={{ animation: 'fadeIn 0.3s ease-out' }}>
      <Box sx={{ display: 'flex', alignItems: 'center', gap: 2, mb: 4 }}>
        <Psychology sx={{ fontSize: 32, color: '#8E33FF' }} />
        <Box>
          <Typography variant="h3" sx={{ fontWeight: 800 }}>ML Insights</Typography>
          <Typography sx={{ color: 'text.secondary' }}>AI-powered anomaly detection & care coverage</Typography>
        </Box>
      </Box>

      <Grid container spacing={3}>
        {/* Anomaly Flags */}
        <Grid item xs={12} md={6}>
          <Card sx={{ borderRadius: '16px', height: '100%' }}>
            <CardContent sx={{ p: 3 }}>
              <Typography sx={{ fontWeight: 700, mb: 2, display: 'flex', alignItems: 'center', gap: 1 }}>
                <Warning sx={{ color: '#FF5630' }} /> Caregiver Anomalies
              </Typography>
              {(anomalyData?.anomalies || []).length === 0 ? (
                <Box sx={{ textAlign: 'center', py: 4 }}>
                  <CheckCircle sx={{ fontSize: 48, color: '#22C55E', mb: 1 }} />
                  <Typography sx={{ fontWeight: 600 }}>No anomalies detected</Typography>
                </Box>
              ) : (
                (anomalyData?.anomalies || []).map((a: any, i: number) => (
                  <Box key={i} sx={{ mb: 2, p: 2, borderRadius: '12px', bgcolor: alpha('#FF5630', 0.04), border: '1px solid', borderColor: alpha('#FF5630', 0.2) }}>
                    <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 1 }}>
                      <Typography sx={{ fontWeight: 600, fontSize: 14 }}>{a.caregiver_name}</Typography>
                      <Chip label={a.date} size="small" variant="outlined" sx={{ fontSize: 10 }} />
                    </Box>
                    {a.reasons.map((r: string, j: number) => (
                      <Typography key={j} sx={{ fontSize: 12, color: '#FF5630', display: 'flex', alignItems: 'center', gap: 0.5 }}>
                        • {r}
                      </Typography>
                    ))}
                  </Box>
                ))
              )}
            </CardContent>
          </Card>
        </Grid>

        {/* Coverage Scores */}
        <Grid item xs={12} md={6}>
          <Card sx={{ borderRadius: '16px', height: '100%' }}>
            <CardContent sx={{ p: 3 }}>
              <Typography sx={{ fontWeight: 700, mb: 2 }}>Resident Coverage Scores</Typography>
              <TableContainer>
                <Table size="small">
                  <TableHead>
                    <TableRow>
                      <TableCell>Resident</TableCell><TableCell>Room</TableCell>
                      <TableCell>Score</TableCell><TableCell>Grade</TableCell>
                    </TableRow>
                  </TableHead>
                  <TableBody>
                    {(coverageData?.scores || []).map((s: any) => (
                      <TableRow key={s.resident_id}>
                        <TableCell>
                          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                            {s.alert && <Warning sx={{ fontSize: 16, color: '#FF5630' }} />}
                            <Typography sx={{ fontSize: 13, fontWeight: s.alert ? 700 : 400 }}>{s.resident_name}</Typography>
                          </Box>
                        </TableCell>
                        <TableCell sx={{ fontSize: 13 }}>{s.room_number}</TableCell>
                        <TableCell>
                          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                            <LinearProgress variant="determinate" value={s.score}
                              sx={{ flex: 1, height: 6, borderRadius: 3, bgcolor: alpha('#919EAB', 0.12),
                                '& .MuiLinearProgress-bar': { bgcolor: gradeColor[s.grade] || '#919EAB', borderRadius: 3 } }} />
                            <Typography sx={{ fontSize: 12, fontWeight: 700, minWidth: 30 }}>{s.score}</Typography>
                          </Box>
                        </TableCell>
                        <TableCell>
                          <Chip label={s.grade} size="small"
                            sx={{ fontWeight: 700, fontSize: 11, bgcolor: alpha(gradeColor[s.grade] || '#919EAB', 0.12), color: gradeColor[s.grade] }} />
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </TableContainer>
            </CardContent>
          </Card>
        </Grid>
      </Grid>
    </Box>
  );
}
