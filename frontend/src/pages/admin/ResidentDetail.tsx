/**
 * Admin Resident Detail — same as caregiver view but with edit capabilities.
 */
import { useParams, useNavigate } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { Box, Typography, Button, Skeleton } from '@mui/material';
import { ArrowBack, Edit } from '@mui/icons-material';
import ResidentView from '../caregiver/ResidentView';

export default function ResidentDetail() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();

  return (
    <Box>
      <Box sx={{ display: 'flex', alignItems: 'center', gap: 2, mb: 3 }}>
        <Button startIcon={<ArrowBack />} onClick={() => navigate('/admin/residents')} sx={{ color: 'text.secondary' }}>Back</Button>
        <Box sx={{ flex: 1 }} />
        <Button variant="outlined" startIcon={<Edit />} onClick={() => navigate(`/admin/residents/${id}/edit`)}
          sx={{ borderRadius: '10px', borderColor: '#00A76F', color: '#00A76F' }}>
          Edit Resident
        </Button>
      </Box>
      <ResidentView />
    </Box>
  );
}
