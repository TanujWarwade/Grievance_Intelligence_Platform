import React, { useEffect, useRef } from "react";
import L from "leaflet";
import "leaflet/dist/leaflet.css";

// Simplified Madhya Pradesh boundary polygon for visual context even offline
const MP_OUTLINE_COORDS = [
  [26.82, 78.05],
  [26.55, 79.05],
  [25.60, 78.65],
  [25.10, 79.95],
  [24.95, 81.95],
  [24.20, 82.75],
  [22.65, 81.85],
  [21.75, 80.75],
  [21.35, 79.10],
  [21.15, 76.60],
  [21.45, 74.35],
  [22.75, 74.15],
  [23.95, 74.65],
  [24.85, 75.75],
  [25.35, 76.75],
  [26.15, 77.35],
  [26.82, 78.05],
];

const DEPT_COLORS = {
  "Public Health Engineering (Drinking Water)": "#0284c7",
  "Energy (Electricity)": "#d97706",
  "Public Works (Roads)": "#475569",
  "Public Health & Family Welfare (Healthcare)": "#e11d48",
  "School Education": "#7c3aed",
  "Food & Civil Supplies (PDS)": "#059669",
};

function getMetricColor(district, mode) {
  if (mode === "department") {
    return DEPT_COLORS[district.dominant_department] || "#1b3668";
  }
  if (mode === "hotspot") {
    if (district.hotspot_score >= 70) return "#dc2626";
    if (district.hotspot_score >= 55) return "#ea580c";
    return "#0f766e";
  }
  if (mode === "repeat") {
    if (district.repeat_rate_pct >= 45) return "#be123c";
    if (district.repeat_rate_pct >= 30) return "#d97706";
    return "#2563eb";
  }
  // Distribution density
  if (district.density_index >= 75) return "#0b1933";
  if (district.density_index >= 45) return "#274c8f";
  return "#0284c7";
}

export default function MpDistrictMap({ districts, selectedDistrict, onSelectDistrict, mode = "hotspot" }) {
  const mapRef = useRef(null);
  const mapInstanceRef = useRef(null);
  const layerGroupRef = useRef(null);

  useEffect(() => {
    if (!mapRef.current || mapInstanceRef.current) return;

    const map = L.map(mapRef.current, {
      center: [23.45, 78.2],
      zoom: 6,
      minZoom: 5,
      maxZoom: 10,
      scrollWheelZoom: true,
    });

    L.tileLayer("https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png", {
      attribution: "&copy; OpenStreetMap &copy; CARTO",
      maxZoom: 18,
    }).addTo(map);

    // State footprint polygon
    L.polygon(MP_OUTLINE_COORDS, {
      color: "#1b3668",
      weight: 2,
      dashArray: "5, 5",
      fillColor: "#dbeafe",
      fillOpacity: 0.16,
    }).addTo(map);

    layerGroupRef.current = L.layerGroup().addTo(map);
    mapInstanceRef.current = map;

    return () => {
      map.remove();
      mapInstanceRef.current = null;
      layerGroupRef.current = null;
    };
  }, []);

  useEffect(() => {
    const group = layerGroupRef.current;
    if (!group || !districts) return;
    group.clearLayers();

    districts.forEach((d) => {
      const isSelected = selectedDistrict && selectedDistrict.district === d.district;
      const color = getMetricColor(d, mode);
      const baseRadius =
        mode === "hotspot"
          ? 8 + (d.hotspot_score / 100) * 16
          : 8 + (d.density_index / 100) * 16;

      const marker = L.circleMarker([d.lat, d.lng], {
        radius: isSelected ? baseRadius + 4 : baseRadius,
        color: isSelected ? "#f59e0b" : "#ffffff",
        weight: isSelected ? 3.5 : 2,
        fillColor: color,
        fillOpacity: 0.85,
      });

      marker.bindTooltip(
        `<div style="font-family: Inter, sans-serif; min-width: 175px;">
          <div style="font-weight: 700; color: #0b1933; font-size: 13px;">${d.district} (${d.region})</div>
          <div style="font-size: 11px; color: #475569; margin-top: 3px;">
            Total: <b>${d.total_complaints}</b> • Repeat: <b>${d.repeat_complaints}</b> (${d.repeat_rate_pct}%)<br/>
            Hotspot Score: <b>${d.hotspot_score}</b> • Resolved: <b>${d.resolution_pct}%</b><br/>
            Top Dept: <b>${d.dominant_department.split("(").pop().replace(")", "")}</b>
          </div>
        </div>`,
        { direction: "top", offset: [0, -6] }
      );

      marker.on("click", () => {
        if (onSelectDistrict) onSelectDistrict(d);
      });

      marker.addTo(group);
    });
  }, [districts, selectedDistrict, mode, onSelectDistrict]);

  return (
    <div
      role="region"
      aria-label="Interactive Madhya Pradesh district grievance map"
      className="relative w-full h-[440px] rounded-xl overflow-hidden border border-slate-200 bg-slate-100"
    >
      <div ref={mapRef} className="w-full h-full" />
      <div className="absolute bottom-3 left-3 z-[400] bg-white/95 backdrop-blur rounded-lg border border-slate-200 px-3 py-2 text-[11px] shadow-sm space-y-1">
        <p className="font-semibold text-navy-900">
          {mode === "hotspot" && "Hotspot Risk Intensity"}
          {mode === "distribution" && "Complaint Volume Density"}
          {mode === "repeat" && "Repeat Grievance Rate"}
          {mode === "department" && "Dominant Departmental Issue"}
        </p>
        <div className="flex items-center gap-3 text-slate-600">
          <span className="inline-flex items-center gap-1">
            <span className="w-2.5 h-2.5 rounded-full bg-rose-600 inline-block" /> High / Critical
          </span>
          <span className="inline-flex items-center gap-1">
            <span className="w-2.5 h-2.5 rounded-full bg-amber-600 inline-block" /> Moderate
          </span>
          <span className="inline-flex items-center gap-1">
            <span className="w-2.5 h-2.5 rounded-full bg-sky-600 inline-block" /> Baseline
          </span>
        </div>
      </div>
    </div>
  );
}
