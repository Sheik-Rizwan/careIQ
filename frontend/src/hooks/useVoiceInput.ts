/**
 * useVoiceInput — dual-mode voice input hook.
 * Mode A: Web Speech API (instant, free)
 * Mode B: Whisper API fallback (accurate, multilingual)
 */
import { useState, useRef, useCallback } from 'react';
import { voiceApi } from '../api/client';

interface UseVoiceInputOptions {
  onTranscript?: (text: string) => void;
  preferWhisper?: boolean;
  language?: string;
}

interface UseVoiceInputReturn {
  isRecording: boolean;
  isTranscribing: boolean;
  transcript: string;
  startRecording: () => void;
  stopRecording: () => void;
  error: string | null;
}

export function useVoiceInput(options: UseVoiceInputOptions = {}): UseVoiceInputReturn {
  const [isRecording, setIsRecording] = useState(false);
  const [isTranscribing, setIsTranscribing] = useState(false);
  const [transcript, setTranscript] = useState('');
  const [error, setError] = useState<string | null>(null);

  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const chunksRef = useRef<Blob[]>([]);
  const recognitionRef = useRef<any>(null);

  const startRecording = useCallback(async () => {
    setError(null);
    setTranscript('');

    // Try Web Speech API first (unless Whisper is preferred)
    if (!options.preferWhisper && 'webkitSpeechRecognition' in window) {
      try {
        const SpeechRecognition = (window as any).webkitSpeechRecognition;
        const recognition = new SpeechRecognition();
        recognition.continuous = true;
        recognition.interimResults = true;
        recognition.lang = options.language || 'en-US';

        let finalTranscript = '';
        recognition.onresult = (event: any) => {
          let interim = '';
          for (let i = event.resultIndex; i < event.results.length; i++) {
            if (event.results[i].isFinal) {
              finalTranscript += event.results[i][0].transcript + ' ';
            } else {
              interim += event.results[i][0].transcript;
            }
          }
          const current = finalTranscript + interim;
          setTranscript(current);
          options.onTranscript?.(current);
        };

        recognition.onerror = (e: any) => {
          setError(`Speech recognition error: ${e.error}`);
          setIsRecording(false);
        };

        recognition.onend = () => setIsRecording(false);
        recognition.start();
        recognitionRef.current = recognition;
        setIsRecording(true);
        return;
      } catch {
        // Fall through to Whisper
      }
    }

    // Whisper fallback: record audio via MediaRecorder
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const mediaRecorder = new MediaRecorder(stream, { mimeType: 'audio/webm' });
      chunksRef.current = [];

      mediaRecorder.ondataavailable = (e) => {
        if (e.data.size > 0) chunksRef.current.push(e.data);
      };

      mediaRecorder.onstop = async () => {
        stream.getTracks().forEach((t) => t.stop());
        const blob = new Blob(chunksRef.current, { type: 'audio/webm' });

        if (blob.size > 0) {
          setIsTranscribing(true);
          try {
            const { data } = await voiceApi.transcribe(blob, options.language);
            setTranscript(data.text);
            options.onTranscript?.(data.text);
          } catch (err: any) {
            setError('Transcription failed. Please try again.');
          } finally {
            setIsTranscribing(false);
          }
        }
      };

      mediaRecorder.start();
      mediaRecorderRef.current = mediaRecorder;
      setIsRecording(true);
    } catch (err: any) {
      setError('Microphone access denied. Please allow microphone permissions.');
    }
  }, [options]);

  const stopRecording = useCallback(() => {
    if (recognitionRef.current) {
      recognitionRef.current.stop();
      recognitionRef.current = null;
    }
    if (mediaRecorderRef.current && mediaRecorderRef.current.state === 'recording') {
      mediaRecorderRef.current.stop();
      mediaRecorderRef.current = null;
    }
    setIsRecording(false);
  }, []);

  return { isRecording, isTranscribing, transcript, startRecording, stopRecording, error };
}
