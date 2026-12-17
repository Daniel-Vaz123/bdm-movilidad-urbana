import { createTheme } from "@mui/material/styles";

const theme = createTheme({
  palette: {
    background: { default: "#F1F5F9" },
    primary:    { main: "#2563EB", dark: "#0F172A", contrastText: "#fff" },
    success:    { main: "#10B981" },
    warning:    { main: "#F59E0B" },
    error:      { main: "#EF4444" },
    info:       { main: "#06B6D4" },
  },
  shape: { borderRadius: 10 },
  typography: { fontFamily: '"Inter","Roboto","Helvetica Neue",Arial,sans-serif' },
  components: {
    MuiCard: {
      defaultProps: { elevation: 0 },
      styleOverrides: {
        root: {
          border: "1px solid #E2E8F0",
          borderRadius: 10,
        },
      },
    },
    MuiPaper: {
      styleOverrides: { root: { backgroundImage: "none" } },
    },
  },
});

export default theme;