/**
 * CareIQ MUI Theme — Minimal UI style with dark sidebar and #00A76F accent.
 */
import { createTheme, alpha } from '@mui/material/styles';

const PRIMARY = {
  main: '#00A76F',
  light: '#5BE49B',
  dark: '#007B55',
  contrastText: '#FFFFFF',
};

const SECONDARY = {
  main: '#8E33FF',
  light: '#C684FF',
  dark: '#5119B7',
  contrastText: '#FFFFFF',
};

const GREY = {
  100: '#F9FAFB',
  200: '#F4F6F8',
  300: '#DFE3E8',
  400: '#C4CDD5',
  500: '#919EAB',
  600: '#637381',
  700: '#454F5B',
  800: '#1C252E',
  900: '#141A21',
};

export const theme = createTheme({
  palette: {
    primary: PRIMARY,
    secondary: SECONDARY,
    error: { main: '#FF5630', light: '#FFAC82', dark: '#B71D18' },
    warning: { main: '#FFAB00', light: '#FFD666', dark: '#B76E00' },
    info: { main: '#00B8D9', light: '#61F3F3', dark: '#006C9C' },
    success: { main: '#22C55E', light: '#77ED8B', dark: '#118D57' },
    grey: GREY,
    text: {
      primary: GREY[800],
      secondary: GREY[600],
      disabled: GREY[500],
    },
    background: {
      default: GREY[100],
      paper: '#FFFFFF',
    },
    divider: alpha(GREY[500], 0.2),
    action: {
      hover: alpha(GREY[500], 0.08),
      selected: alpha(GREY[500], 0.16),
      disabled: alpha(GREY[500], 0.8),
      disabledBackground: alpha(GREY[500], 0.24),
      focus: alpha(GREY[500], 0.24),
    },
  },
  typography: {
    fontFamily: "'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif",
    h1: { fontWeight: 800, fontSize: '2.5rem', lineHeight: 1.2 },
    h2: { fontWeight: 700, fontSize: '2rem', lineHeight: 1.3 },
    h3: { fontWeight: 700, fontSize: '1.5rem', lineHeight: 1.4 },
    h4: { fontWeight: 700, fontSize: '1.25rem', lineHeight: 1.4 },
    h5: { fontWeight: 600, fontSize: '1.125rem', lineHeight: 1.5 },
    h6: { fontWeight: 600, fontSize: '1rem', lineHeight: 1.5 },
    subtitle1: { fontWeight: 600, fontSize: '1rem', lineHeight: 1.5 },
    subtitle2: { fontWeight: 600, fontSize: '0.875rem', lineHeight: 1.57 },
    body1: { fontSize: '1rem', lineHeight: 1.5 },
    body2: { fontSize: '0.875rem', lineHeight: 1.57 },
    caption: { fontSize: '0.75rem', lineHeight: 1.5 },
    overline: { fontSize: '0.75rem', fontWeight: 700, lineHeight: 1.5, textTransform: 'uppercase' },
    button: { fontWeight: 700, fontSize: '0.875rem', textTransform: 'none' },
  },
  shape: { borderRadius: 12 },
  shadows: [
    'none',
    `0 1px 2px 0 ${alpha(GREY[500], 0.16)}`,
    `0 1px 2px 0 ${alpha(GREY[500], 0.16)}`,
    `0 4px 8px 0 ${alpha(GREY[500], 0.16)}`,
    `0 8px 16px 0 ${alpha(GREY[500], 0.16)}`,
    `0 12px 24px -4px ${alpha(GREY[500], 0.16)}`,
    `0 16px 32px -4px ${alpha(GREY[500], 0.16)}`,
    `0 20px 40px -4px ${alpha(GREY[500], 0.24)}`,
    `0 24px 48px 0 ${alpha(GREY[500], 0.16)}`,
    ...Array(16).fill('none'),
  ] as any,
  components: {
    MuiCssBaseline: {
      styleOverrides: {
        '*': { boxSizing: 'border-box' },
        html: { scrollBehavior: 'smooth' },
        body: { backgroundColor: GREY[100] },
      },
    },
    MuiButton: {
      styleOverrides: {
        root: {
          borderRadius: 8,
          padding: '8px 22px',
          boxShadow: 'none',
          '&:hover': { boxShadow: 'none' },
        },
        containedPrimary: {
          background: `linear-gradient(135deg, ${PRIMARY.main} 0%, ${PRIMARY.dark} 100%)`,
          '&:hover': {
            background: `linear-gradient(135deg, ${PRIMARY.dark} 0%, ${PRIMARY.main} 100%)`,
          },
        },
      },
    },
    MuiCard: {
      styleOverrides: {
        root: {
          borderRadius: 16,
          boxShadow: `0 0 2px ${alpha(GREY[500], 0.2)}, 0 12px 24px -4px ${alpha(GREY[500], 0.12)}`,
          position: 'relative' as const,
          overflow: 'hidden',
        },
      },
    },
    MuiPaper: {
      styleOverrides: {
        root: { backgroundImage: 'none' },
      },
    },
    MuiTextField: {
      styleOverrides: {
        root: {
          '& .MuiOutlinedInput-root': {
            borderRadius: 8,
            '&:hover .MuiOutlinedInput-notchedOutline': {
              borderColor: PRIMARY.main,
            },
          },
        },
      },
    },
    MuiChip: {
      styleOverrides: {
        root: { fontWeight: 600, borderRadius: 8 },
      },
    },
    MuiAvatar: {
      styleOverrides: {
        root: {
          fontWeight: 600,
        },
      },
    },
    MuiDrawer: {
      styleOverrides: {
        paper: {
          backgroundColor: GREY[900],
          color: GREY[500],
        },
      },
    },
    MuiTableCell: {
      styleOverrides: {
        head: {
          fontWeight: 600,
          backgroundColor: GREY[200],
        },
      },
    },
  },
});
