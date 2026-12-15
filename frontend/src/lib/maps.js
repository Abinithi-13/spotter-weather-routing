let promise;

export function loadGoogleMaps() {
  if (promise) return promise;
  const key = import.meta.env.VITE_GOOGLE_MAPS_API_KEY;
  if (!key || key.startsWith("your_")) {
    return Promise.reject(new Error("VITE_GOOGLE_MAPS_API_KEY is not configured, so the map cannot load."));
  }
  promise = new Promise((resolve, reject) => {
    window.gm_authFailure = () => { promise = null; reject(new Error("Google Maps rejected the API key (check restrictions and billing).")); };
    window.__gmapsReady = async () => {
      try {
        await Promise.all(["core", "maps", "marker", "geometry"].map((l) => google.maps.importLibrary(l)));
        resolve(google.maps);
      } catch (e) { promise = null; reject(e); }
    };
    const s = document.createElement("script");
    s.src = `https://maps.googleapis.com/maps/api/js?key=${encodeURIComponent(key)}&v=weekly&loading=async&callback=__gmapsReady`;
    s.async = true;
    s.onerror = () => { promise = null; reject(new Error("Failed to load the Google Maps script.")); };
    document.head.appendChild(s);
  });
  return promise;
}
