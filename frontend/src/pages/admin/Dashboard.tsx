/**
 * Admin Dashboard — stat cards, activity feed, online caregivers.
 */
import { useQuery } from '@tanstack/react-query';
import {
  Box, Typography, Card, CardContent, Grid, Avatar, Chip, List,
  ListItem, ListItemAvatar, ListItemText, alpha, Skeleton, LinearProgress,
} from '@mui/material';
import { People, Person, SmartToy, CheckCircle, FiberManualRecord } from '@mui/icons-material';
import { residentsApi, trackingApi, auditApi, mlApi } from '../../api/client';

const StatCard = ({ icon, label, value, color, sub }: any) => (
  <Card sx={{ borderRadius: '16px', position: 'relative', overflow: 'hidden' }}>
    <CardContent sx={{ p: 3 }}>
      <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
        <Box>
          <Typography sx={{ fontSize: 13, color: 'text.secondary', fontWeight: 600, mb: 1 }}>{label}</Typography>
          <Typography sx={{ fontSize: 32, fontWeight: 800, lineHeight: 1 }}>{value}</Typography>
          {sub && <Typography sx={{ fontSize: 12, color: 'text.secondary', mt: 0.5 }}>{sub}</Typography>}
        </Box>
        <Avatar sx={{ width: 48, height: 48, bgcolor: alpha(color, 0.12) }}>
          {icon}
        </Avatar>
      </Box>
    </CardContent>
    <Box sx={{ position: 'absolute', bottom: 0, left: 0, right: 0, height: 4, background: `linear-gradient(90deg, ${color} 0%, transparent 100%)` }} />
  </Card>
);

export default function AdminDashboard() {
  const { data: residents, isLoading: residentsLoading } = useQuery({
    queryKey: ['admin-residents'], queryFn: () => residentsApi.list({ page_size: 200 }).then((r) => r.data),
  });

  const { data: liveData } = useQuery({
    queryKey: ['tracking-live'], queryFn: () => trackingApi.getLive().then((r) => r.data),
    refetchInterval: 30000,
  });

  const { data: auditData } = useQuery({
    queryKey: ['audit-recent'], queryFn: () => auditApi.list({ page_size: 10 }).then((r) => r.data),
  });

  const { data: coverageData } = useQuery({
    queryKey: ['coverage'], queryFn: () => mlApi.getCoverage().then((r) => r.data),
  });

  const totalResidents = residents?.total || 0;
  const onlineStaff = liveData?.online_count || 0;
  const alertResidents = coverageData?.scores?.filter((s: any) => s.alert)?.length || 0;

  return (
    <Box sx={{ animation: 'fadeIn 0.4s ease-out' }}>
      <Typography variant="h3" sx={{ fontWeight: 800, mb: 0.5 }}>Dashboard</Typography>
      <Typography sx={{ color: 'text.secondary', fontSize: 16, mb: 4 }}>
        Overview of your care home
      </Typography>

      {/* Stat Cards */}
      <Grid container spacing={3} sx={{ mb: 4 }}>
        <Grid item xs={12} sm={6} md={3}>
          <StatCard icon={<People sx={{ color: '#00A76F' }} />} label="Total Residents" value={totalResidents} color="#00A76F" />
        </Grid>
        <Grid item xs={12} sm={6} md={3}>
          <StatCard icon={<Person sx={{ color: '#00B8D9' }} />} label="Staff Online" value={onlineStaff} color="#00B8D9" sub="right now" />
        </Grid>
        <Grid item xs={12} sm={6} md={3}>
          <StatCard icon={<SmartToy sx={{ color: '#8E33FF' }} />} label="AI Queries Today" value={auditData?.total || 0} color="#8E33FF" />
        </Grid>
        <Grid item xs={12} sm={6} md={3}>
          <StatCard icon={<CheckCircle sx={{ color: '#FFAB00' }} />} label="Need Attention" value={alertResidents} color={alertResidents > 0 ? '#FF5630' : '#22C55E'} />
        </Grid>
      </Grid>

      <Grid container spacing={3}>
        {/* Online Caregivers */}
        <Grid item xs={12} md={5}>
          <Card sx={{ borderRadius: '16px', height: '100%' }}>
            <CardContent sx={{ p: 3 }}>
              <Typography sx={{ fontWeight: 700, mb: 2 }}>Caregivers Online</Typography>
              <List>
                {(liveData?.caregivers || []).map((c: any) => (
                  <ListItem key={c.user_id} sx={{ px: 0 }}>
                    <ListItemAvatar>
                      <Avatar sx={{ width: 36, height: 36, bgcolor: alpha('#00A76F', 0.12), color: '#00A76F' }}>
                        {c.name?.[0]}
                      </Avatar>
                    </ListItemAvatar>
                    <ListItemText
                      primary={<Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                        <FiberManualRecord sx={{ fontSize: 8, color: '#22C55E' }} />
                        <Typography sx={{ fontWeight: 600, fontSize: 14 }}>{c.name}</Typography>
                      </Box>}
                      secondary={`${c.today_stats.residents_served} residents • ${c.today_stats.notes_added} notes`}
                    />
                  </ListItem>
                ))}
                {(!liveData?.caregivers || liveData.caregivers.length === 0) && (
                  <Typography sx={{ color: 'text.secondary', fontSize: 14, py: 2 }}>
                    No caregivers online
                  </Typography>
                )}
              </List>
            </CardContent>
          </Card>
        </Grid>

        {/* Recent Audit Activity */}
        <Grid item xs={12} md={7}>
          <Card sx={{ borderRadius: '16px', height: '100%' }}>
            <CardContent sx={{ p: 3 }}>
              <Typography sx={{ fontWeight: 700, mb: 2 }}>Recent Activity</Typography>
              <List>
                {(auditData?.logs || []).slice(0, 8).map((log: any) => (
                  <ListItem key={log.id} sx={{ px: 0, py: 1 }}>
                    <ListItemText
                      primary={
                        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                          <Chip label={log.action_type.replace(/_/g, ' ')} size="small"
                            sx={{ fontSize: 10, fontWeight: 600, bgcolor: alpha('#00B8D9', 0.08), color: '#006C9C' }} />
                          <Typography sx={{ fontSize: 13 }}>
                            {log.user_name || 'System'} on {log.entity_type}
                          </Typography>
                        </Box>
                      }
                      secondary={new Date(log.created_at).toLocaleString()}
                    />
                  </ListItem>
                ))}
              </List>
            </CardContent>
          </Card>
        </Grid>
      </Grid>
    </Box>
  );
}
