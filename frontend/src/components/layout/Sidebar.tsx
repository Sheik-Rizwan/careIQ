/**
 * Sidebar — Dark sidebar navigation with Minimal UI style.
 */
import { useLocation, useNavigate } from 'react-router-dom';
import {
  Box, Drawer, List, ListItemButton, ListItemIcon, ListItemText,
  Typography, Avatar, Divider, alpha,
} from '@mui/material';
import {
  Dashboard, People, PersonAdd, Assessment, Security,
  Backup, SmartToy, Psychology, Timeline, Logout,
} from '@mui/icons-material';
import { useAuthStore } from '../../store/authStore';
import { authApi } from '../../api/client';

const SIDEBAR_WIDTH = 280;

const adminNavItems = [
  { label: 'Dashboard', icon: <Dashboard />, path: '/admin/dashboard' },
  { label: 'Residents', icon: <People />, path: '/admin/residents' },
  { label: 'Staff', icon: <PersonAdd />, path: '/admin/staff' },
  { label: 'Tracking', icon: <Timeline />, path: '/admin/tracking' },
  { label: 'Audit Logs', icon: <Security />, path: '/admin/audit' },
  { label: 'Backups', icon: <Backup />, path: '/admin/backups' },
  { label: 'AI Assistant', icon: <SmartToy />, path: '/admin/ai' },
  { label: 'ML Insights', icon: <Psychology />, path: '/admin/ml' },
];

const caregiverNavItems = [
  { label: 'Dashboard', icon: <Dashboard />, path: '/caregiver/dashboard' },
];

interface SidebarProps {
  variant: 'admin' | 'caregiver';
}

export default function Sidebar({ variant }: SidebarProps) {
  const location = useLocation();
  const navigate = useNavigate();
  const { user, logout } = useAuthStore();
  const items = variant === 'admin' ? adminNavItems : caregiverNavItems;

  const handleLogout = async () => {
    try { await authApi.logout(); } catch {} 
    logout();
    navigate('/login');
  };

  return (
    <Drawer
      variant="permanent"
      sx={{
        width: SIDEBAR_WIDTH,
        flexShrink: 0,
        '& .MuiDrawer-paper': {
          width: SIDEBAR_WIDTH,
          boxSizing: 'border-box',
          background: 'linear-gradient(180deg, #1C252E 0%, #141A21 100%)',
          borderRight: 'none',
          display: 'flex',
          flexDirection: 'column',
        },
      }}
    >
      {/* Logo */}
      <Box sx={{ p: 3, display: 'flex', alignItems: 'center', gap: 1.5 }}>
        <Box
          sx={{
            width: 40, height: 40, borderRadius: '12px',
            background: 'linear-gradient(135deg, #00A76F 0%, #5BE49B 100%)',
            display: 'flex', alignItems: 'center', justifyContent: 'center',
          }}
        >
          <Typography sx={{ color: '#fff', fontWeight: 800, fontSize: 18 }}>C</Typography>
        </Box>
        <Box>
          <Typography sx={{ color: '#fff', fontWeight: 700, fontSize: 18, lineHeight: 1.2 }}>
            CareIQ
          </Typography>
          <Typography sx={{ color: '#637381', fontSize: 11, fontWeight: 500 }}>
            {variant === 'admin' ? 'Admin Portal' : 'Caregiver Portal'}
          </Typography>
        </Box>
      </Box>

      <Divider sx={{ borderColor: alpha('#919EAB', 0.12), mx: 2 }} />

      {/* User card */}
      <Box
        sx={{
          mx: 2, my: 2, p: 2, borderRadius: '12px',
          background: alpha('#919EAB', 0.08),
          display: 'flex', alignItems: 'center', gap: 1.5,
        }}
      >
        <Avatar
          sx={{
            width: 36, height: 36,
            background: 'linear-gradient(135deg, #00A76F 0%, #007B55 100%)',
            fontSize: 14, fontWeight: 700,
          }}
        >
          {user?.first_name?.[0]}{user?.last_name?.[0]}
        </Avatar>
        <Box sx={{ overflow: 'hidden' }}>
          <Typography sx={{ color: '#fff', fontWeight: 600, fontSize: 13, whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
            {user?.first_name} {user?.last_name}
          </Typography>
          <Typography sx={{ color: '#919EAB', fontSize: 11 }}>
            {user?.role === 'care_home_admin' ? 'Admin' : 'Caregiver'}
          </Typography>
        </Box>
      </Box>

      {/* Navigation */}
      <List sx={{ px: 2, flex: 1 }}>
        {items.map((item) => {
          const isActive = location.pathname === item.path ||
            (item.path !== '/admin/dashboard' && item.path !== '/caregiver/dashboard' && location.pathname.startsWith(item.path));
          return (
            <ListItemButton
              key={item.path}
              onClick={() => navigate(item.path)}
              sx={{
                borderRadius: '8px',
                mb: 0.5,
                py: 1,
                color: isActive ? '#fff' : '#919EAB',
                bgcolor: isActive ? alpha('#00A76F', 0.16) : 'transparent',
                '&:hover': {
                  bgcolor: isActive ? alpha('#00A76F', 0.24) : alpha('#919EAB', 0.08),
                  color: '#fff',
                },
                transition: 'all 0.2s',
              }}
            >
              <ListItemIcon sx={{ color: isActive ? '#00A76F' : '#919EAB', minWidth: 40 }}>
                {item.icon}
              </ListItemIcon>
              <ListItemText
                primary={item.label}
                primaryTypographyProps={{
                  fontSize: 14,
                  fontWeight: isActive ? 600 : 400,
                }}
              />
              {isActive && (
                <Box
                  sx={{
                    width: 4, height: 24, borderRadius: 2,
                    background: '#00A76F',
                    position: 'absolute', right: 0,
                  }}
                />
              )}
            </ListItemButton>
          );
        })}
      </List>

      {/* Logout */}
      <Box sx={{ p: 2 }}>
        <ListItemButton
          onClick={handleLogout}
          sx={{
            borderRadius: '8px',
            color: '#FF5630',
            '&:hover': { bgcolor: alpha('#FF5630', 0.08) },
          }}
        >
          <ListItemIcon sx={{ color: '#FF5630', minWidth: 40 }}>
            <Logout />
          </ListItemIcon>
          <ListItemText primary="Logout" primaryTypographyProps={{ fontSize: 14, fontWeight: 500 }} />
        </ListItemButton>
      </Box>
    </Drawer>
  );
}
