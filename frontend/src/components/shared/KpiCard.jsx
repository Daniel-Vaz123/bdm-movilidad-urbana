import { Card, CardContent, Typography, Box, Skeleton } from "@mui/material";
import PropTypes from "prop-types";
export default function KpiCard({ label, value, icon: Icon, color, loading }) {
  return (
    <Card>
      <CardContent sx={{ display: "flex", alignItems: "center", gap: 2 }}>
        <Box
          sx={{
            width: 48, height: 48, borderRadius: 2,
            bgcolor: `${color}20`,
            display: "flex", alignItems: "center", justifyContent: "center",
            flexShrink: 0,
          }}
        >
          {Icon && <Icon sx={{ color, fontSize: 26 }} />}
        </Box>
        <Box>
          <Typography variant="caption" color="text.secondary" sx={{ fontWeight: 600, letterSpacing: 0.5, textTransform: "uppercase" }}>
            {label}
          </Typography>
          {loading ? (
            <Skeleton width={80} height={36} />
          ) : (
            <Typography variant="h5" sx={{ fontWeight: 700, color: "text.primary", lineHeight: 1.1 }}>
              {value ?? "—"}
            </Typography>
          )}
        </Box>
      </CardContent>
    </Card>
  );
}
KpiCard.propTypes = {
  label:   PropTypes.string.isRequired,
  value:   PropTypes.oneOfType([PropTypes.string, PropTypes.number]),
  icon:    PropTypes.elementType,
  color:   PropTypes.string,
  loading: PropTypes.bool,
};
KpiCard.defaultProps = { color: "#2563EB", loading: false };