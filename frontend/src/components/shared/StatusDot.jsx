import { Box, Tooltip } from "@mui/material";
import PropTypes from "prop-types";
const COLOR = { connected: "#10B981", error: "#EF4444", unknown: "#94A3B8" };

export default function StatusDot({ status, label }) {
  return (
    <Tooltip title={`${label}: ${status}`} arrow>
      <Box
        component="span"
        sx={{
          display: "inline-block",
          width: 10, height: 10,
          borderRadius: "50%",
          bgcolor: COLOR[status] ?? COLOR.unknown,
          mx: 0.5,
        }}
      />
    </Tooltip>
  );
}
StatusDot.propTypes = { status: PropTypes.string, label: PropTypes.string };
StatusDot.defaultProps = { status: "unknown", label: "" };