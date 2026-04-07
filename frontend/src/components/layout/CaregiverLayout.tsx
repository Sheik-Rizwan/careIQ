/**
 * Caregiver Layout — sidebar + main content + persistent AI button.
 */
import { Outlet } from 'react-router-dom';
import { Box, Fab, Tooltip } from '@mui/material';
import { SmartToy } from '@mui/icons-material';
import Sidebar from './Sidebar';
import ChatPanel from '../ai/ChatPanel';
import { useUIStore } from '../../store/uiStore';

const SIDEBAR_WIDTH = 280;

export default function CaregiverLayout() {
  const { chatPanelOpen, toggleChatPanel } = useUIStore();

  return (
    <Box sx={{ display: 'flex', minHeight: '100vh' }}>
      <Sidebar variant="caregiver" />

      <Box
        component="main"
        sx={{
          flex: 1,
          ml: `${SIDEBAR_WIDTH}px`,
          p: 3,
          maxWidth: `calc(100vw - ${SIDEBAR_WIDTH}px)`,
        }}
      >
        <Outlet />
      </Box>

      <Tooltip title="Ask AI about this resident" placement="left">
        <Fab
          color="primary"
          onClick={toggleChatPanel}
          sx={{
            position: 'fixed',
            bottom: 24,
            right: chatPanelOpen ? 440 : 24,
            background: 'linear-gradient(135deg, #00A76F 0%, #007B55 100%)',
            transition: 'right 0.3s ease',
            zIndex: 1200,
            '&:hover': {
              background: 'linear-gradient(135deg, #007B55 0%, #00A76F 100%)',
              transform: 'scale(1.1)',
            },
          }}
        >
          <SmartToy />
        </Fab>
      </Tooltip>

      <ChatPanel open={chatPanelOpen} onClose={toggleChatPanel} mode="caregiver" />
    </Box>
  );
}
