import PropTypes from "prop-types";
import {
  Chart as ChartJS, CategoryScale, LinearScale, BarElement, Tooltip, Legend,
} from "chart.js";
import { Bar } from "react-chartjs-2";

ChartJS.register(CategoryScale, LinearScale, BarElement, Tooltip, Legend);

const FRANJA_ORDER = ["Madrugada","Valle Temprano","Pico AM","Intermedia","Pico PM","Nocturna"];

export default function DemandChart({ rows }) {
  // Aggregate demand across all routes per franja
  const totals = {};
  FRANJA_ORDER.forEach((f) => { totals[f] = 0; });
  rows.forEach((r) => { if (totals[r.franja_horaria] !== undefined) totals[r.franja_horaria] += r.demanda_total; });

  const data = {
    labels: FRANJA_ORDER,
    datasets: [{
      label: "Pasajeros",
      data: FRANJA_ORDER.map((f) => totals[f]),
      backgroundColor: "#06B6D4",
      borderRadius: 6,
    }],
  };
  const opts = {
    responsive: true,
    plugins: { legend: { display: false } },
    scales: { y: { beginAtZero: true } },
  };
  return <Bar data={data} options={opts} />;
}
DemandChart.propTypes = { rows: PropTypes.array.isRequired };