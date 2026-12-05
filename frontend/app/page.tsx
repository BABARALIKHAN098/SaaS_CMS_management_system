"use client";

import { useEffect, useState } from "react";

type HealthResponse = {
  status: string;
  version: string;
};

export default function Home() {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const apiUrl = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
    fetch(`${apiUrl}/api/v1/health`)
      .then((response) => {
        if (!response.ok) {
          throw new Error(`Backend returned ${response.status}`);
        }
        return response.json() as Promise<HealthResponse>;
      })
      .then(setHealth)
      .catch((cause: unknown) => {
        setError(cause instanceof Error ? cause.message : "Unable to reach the backend");
      });
  }, []);

  return (
    <main>
      <h1>Student Portal</h1>
      <p>
        Backend status:{" "}
        {health ? `${health.status} (version ${health.version})` : error ?? "Loading..."}
      </p>
    </main>
  );
}
