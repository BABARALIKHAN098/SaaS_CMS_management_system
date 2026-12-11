"use client";

import { useState } from "react";

export function TenantMark({ name, logo }: { name: string; logo?: string | null }) {
  const [failedLogo, setFailedLogo] = useState<string>();
  const usable = logo && (/^https:\/\//i.test(logo) || /^\/(?!\/)/.test(logo)) && failedLogo !== logo;

  return (
    <span className="brand-mark" aria-hidden="true">
      {usable ? (
        // Tenant image URLs are browser-loaded directly so the portal never proxies them.
        // eslint-disable-next-line @next/next/no-img-element
        <img src={logo} alt="" width={38} height={38} decoding="async" onError={() => setFailedLogo(logo)} />
      ) : name.charAt(0)}
    </span>
  );
}
