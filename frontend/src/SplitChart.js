import React from "react";
import { Pie } from "react-chartjs-2";
import { Chart, ArcElement, Tooltip, Legend } from "chart.js";
Chart.register(ArcElement, Tooltip, Legend);

export default function SplitChart({ data }) {
  if (!data) return null;
  const labels = Object.keys(data);
  const values = labels.map(l => data[l].amount);

  const chartData = {
    labels,
    datasets: [
      {
        data: values,
        backgroundColor: ["#4F46E5", "#EF4444", "#10B981", "#F59E0B"]
      }
    ]
  };

  return (
    <div style={{ width: 300 }}>
      <Pie data={chartData} />
    </div>
  );
}
