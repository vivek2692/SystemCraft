import { useEffect, useState } from "react";

type Health = {
  status: string;
  app: string;
  version: string;
  env: string;
};

const API_URL = "http://localhost:8001/api/v1/health";


function App() {

  const [health, setHealth] = useState<Health | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetch(API_URL)
      .then((res) => {
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        return res.json() as Promise<Health>;
      })
      .then(setHealth)
      .catch((err: Error) => setError(err.message));
  }, []);  

  return (
      <main style={{ fontFamily: "sans-serif", padding: 32 }}>
        <h1>SystemCraft</h1>
        <p>Test your architecture before you build it.</p>
        {health && (
          <p>
            Backend: {health.status} (v{health.version}, {health.env})
          </p>
        )}
        {error && <p>Backend unavailable: {error}</p>}
        {!health && !error && <p>Checking backend...</p>}
      </main>
  )
}

export default App
