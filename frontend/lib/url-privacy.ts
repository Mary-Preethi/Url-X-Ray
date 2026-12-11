const MAX_URL_LENGTH = 2048;

const SENSITIVE_PARAM_KEYS = new Set([
  "token",
  "auth",
  "key",
  "api_key",
  "apikey",
  "secret",
  "password",
  "passwd",
  "pwd",
  "session",
  "sid",
  "sig",
  "signature",
  "code",
  "jwt",
  "bearer",
  "access_token",
  "refresh_token",
  "id_token",
  "credential",
  "credentials",
  "private",
  "oob",
  "state",
  "nonce",
  "client_secret",
]);

function isSensitiveKey(key: string): boolean {
  const lowered = key.trim().toLowerCase();
  if (SENSITIVE_PARAM_KEYS.has(lowered)) return true;
  return (
    lowered.includes("token") ||
    lowered.includes("secret") ||
    lowered.includes("password") ||
    lowered.includes("passwd") ||
    lowered.includes("api_key") ||
    lowered.includes("apikey") ||
    lowered.includes("auth")
  );
}

export interface UrlValidationResult {
  valid: boolean;
  error?: string;
  redactedDisplay?: string;
  redactedParams: string[];
}

/**
 * Validates URL syntax strictly for HTTP/HTTPS and produces a privacy-redacted
 * representation for UI display and client-side state.
 */
export function validateAndRedactUrlInput(rawInput: string): UrlValidationResult {
  const trimmed = rawInput.trim();

  if (!trimmed) {
    return {
      valid: false,
      error: "Enter an HTTP or HTTPS URL to inspect.",
      redactedParams: [],
    };
  }

  if (trimmed.length > MAX_URL_LENGTH) {
    return {
      valid: false,
      error: `URL exceeds the ${MAX_URL_LENGTH}-character inspection limit.`,
      redactedParams: [],
    };
  }

  if (/\s/.test(trimmed)) {
    return {
      valid: false,
      error: "Malformed URL: whitespace is not permitted inside a URL.",
      redactedParams: [],
    };
  }

  let parsed: URL;
  try {
    parsed = new URL(trimmed);
  } catch {
    return {
      valid: false,
      error: "Malformed URL syntax. Include the full scheme, such as https://example.com.",
      redactedParams: [],
    };
  }

  const scheme = parsed.protocol.toLowerCase();
  if (scheme !== "http:" && scheme !== "https:") {
    return {
      valid: false,
      error: `Unsupported scheme "${scheme.replace(":", "")}". Only HTTP and HTTPS URLs are accepted.`,
      redactedParams: [],
    };
  }

  if (parsed.username || parsed.password) {
    return {
      valid: false,
      error: "URLs containing embedded credentials (user:pass@) are rejected for security.",
      redactedParams: [],
    };
  }

  if (!parsed.hostname || parsed.hostname.startsWith(".") || parsed.hostname.endsWith(".")) {
    return {
      valid: false,
      error: "Malformed hostname detected.",
      redactedParams: [],
    };
  }

  const redactedParams: string[] = [];
  const safeParams = new URLSearchParams();
  parsed.searchParams.forEach((value, key) => {
    if (isSensitiveKey(key)) {
      redactedParams.push(key);
      safeParams.append(key, "[REDACTED]");
    } else {
      safeParams.append(key, value);
    }
  });

  const safeUrl = new URL(parsed.toString());
  safeUrl.search = safeParams.toString();
  if (safeUrl.hash && safeUrl.hash.includes("=")) {
    safeUrl.hash = "#[FRAGMENT_REDACTED]";
  }

  return {
    valid: true,
    redactedDisplay: safeUrl.toString(),
    redactedParams: Array.from(new Set(redactedParams)),
  };
}
