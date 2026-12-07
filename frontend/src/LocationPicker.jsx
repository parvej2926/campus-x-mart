import { useEffect, useRef } from "react";
import L from "leaflet";
import markerIcon from "leaflet/dist/images/marker-icon.png";
import markerIconRetina from "leaflet/dist/images/marker-icon-2x.png";
import markerShadow from "leaflet/dist/images/marker-shadow.png";
import "leaflet/dist/leaflet.css";
import { translate } from "./translations.js";

const DEFAULT_POSITION = [23.7806, 90.407];

function coordinate(value, minimum, maximum) {
  if (value === "" || value === null || value === undefined) return null;
  const parsed = Number(value);
  return Number.isFinite(parsed) && parsed >= minimum && parsed <= maximum ? parsed : null;
}

export default function LocationPicker({ latitude, longitude, onSelect, language }) {
  const mapElement = useRef(null);
  const mapRef = useRef(null);
  const markerRef = useRef(null);
  const onSelectRef = useRef(onSelect);

  useEffect(() => {
    onSelectRef.current = onSelect;
  }, [onSelect]);

  useEffect(() => {
    if (!mapElement.current) return undefined;

    const map = L.map(mapElement.current).setView(DEFAULT_POSITION, 12);
    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
      maxZoom: 19,
    }).addTo(map);
    const marker = L.marker(DEFAULT_POSITION, {
      draggable: true,
      icon: L.icon({
        iconUrl: markerIcon,
        iconRetinaUrl: markerIconRetina,
        shadowUrl: markerShadow,
        iconSize: [25, 41],
        iconAnchor: [12, 41],
        popupAnchor: [1, -34],
        shadowSize: [41, 41],
      }),
    });

    const selectPosition = (position) => {
      marker.setLatLng(position);
      if (!map.hasLayer(marker)) marker.addTo(map);
      onSelectRef.current(position.lat, position.lng);
    };
    const handleMapClick = (event) => selectPosition(event.latlng);
    const handleMarkerDrag = () => selectPosition(marker.getLatLng());

    map.on("click", handleMapClick);
    marker.on("dragend", handleMarkerDrag);
    mapRef.current = map;
    markerRef.current = marker;

    return () => {
      map.off("click", handleMapClick);
      marker.off("dragend", handleMarkerDrag);
      map.remove();
      mapRef.current = null;
      markerRef.current = null;
    };
  }, []);

  useEffect(() => {
    const lat = coordinate(latitude, -90, 90);
    const lng = coordinate(longitude, -180, 180);
    if (lat === null || lng === null || !mapRef.current || !markerRef.current) return;

    const position = L.latLng(lat, lng);
    markerRef.current.setLatLng(position);
    if (!mapRef.current.hasLayer(markerRef.current)) markerRef.current.addTo(mapRef.current);
  }, [latitude, longitude]);

  function selectMapCenter() {
    const center = mapRef.current?.getCenter();
    if (center) onSelectRef.current(center.lat, center.lng);
  }

  return (
    <div className="location-picker">
      <div ref={mapElement} className="location-picker-map" aria-label="Interactive meetup location map" />
      <div className="location-picker-hint">
        <span>{translate("Tap the map or drag the pin to select a meetup point.", language)}</span>
        <button type="button" className="inline-link" onClick={selectMapCenter}>{translate("Select map center", language)}</button>
      </div>
    </div>
  );
}
