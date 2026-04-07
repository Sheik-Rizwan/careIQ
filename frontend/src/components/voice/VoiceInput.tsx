/**
 * VoiceInput — Reusable voice input component with mic button and recording indicator.
 * Dual-mode: Web Speech API (instant) + Whisper fallback (accurate).
 */
import { Box, IconButton, Typography, alpha, CircularProgress } from '@mui/material';
import { Mic, MicOff, Edit } from '@mui/icons-material';
import { useVoiceInput } from '../../hooks/useVoiceInput';

interface VoiceInputProps {
  onTranscript: (text: string) => void;
  language?: string;
  preferWhisper?: boolean;
  size?: 'small' | 'medium';
}

export default function VoiceInput({ onTranscript, language, preferWhisper, size = 'medium' }: VoiceInputProps) {
  const { isRecording, isTranscribing, transcript, startRecording, stopRecording, error } =
    useVoiceInput({ onTranscript, language, preferWhisper });

  const iconSize = size === 'small' ? 20 : 24;
  const buttonSize = size === 'small' ? 32 : 40;

  return (
    <Box sx={{ display: 'inline-flex', alignItems: 'center', gap: 0.5 }}>
      <IconButton
        onMouseDown={startRecording}
        onMouseUp={stopRecording}
        onMouseLeave={stopRecording}
        onTouchStart={startRecording}
        onTouchEnd={stopRecording}
        sx={{
          width: buttonSize,
          height: buttonSize,
          color: isRecording ? '#fff' : '#919EAB',
          bgcolor: isRecording ? '#FF5630' : alpha('#919EAB', 0.08),
          animation: isRecording ? 'recording-pulse 1.5s infinite' : 'none',
          transition: 'all 0.2s',
          '&:hover': {
            bgcolor: isRecording ? '#FF5630' : alpha('#00A76F', 0.12),
            color: isRecording ? '#fff' : '#00A76F',
          },
        }}
      >
        {isTranscribing ? (
          <CircularProgress size={iconSize - 4} sx={{ color: '#00A76F' }} />
        ) : isRecording ? (
          <Mic sx={{ fontSize: iconSize }} />
        ) : (
          <Mic sx={{ fontSize: iconSize }} />
        )}
      </IconButton>

      {isRecording && (
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5, animation: 'fadeIn 0.2s ease' }}>
          <Box
            sx={{
              width: 8, height: 8, borderRadius: '50%',
              bgcolor: '#FF5630',
              animation: 'pulse 1s infinite',
            }}
          />
          <Typography sx={{ fontSize: 11, color: '#FF5630', fontWeight: 600 }}>
            Recording...
          </Typography>
        </Box>
      )}

      {isTranscribing && (
        <Typography sx={{ fontSize: 11, color: '#00A76F', fontWeight: 500 }}>
          Transcribing...
        </Typography>
      )}

      {error && (
        <Typography sx={{ fontSize: 11, color: '#FF5630' }}>
          {error}
        </Typography>
      )}
    </Box>
  );
}
