import {
  API_RETRY_ATTEMPTS,
  API_RETRY_BACKOFF_BASE_MS,
  API_TIMEOUT_MS,
} from "../constants";
import {
  ApiResponse,
  BlogPost,
  Project,
  Info,
  Card,
  ContactForm,
} from "../types";

const DEFAULT_HEADERS = {
  Accept: "application/json",
  "Content-Type": "application/json",
} as const;

class ApiError extends Error {
  status: number;
  constructor(message: string, status: number, options?: ErrorOptions) {
    super(message, options);
    this.name = "ApiError";
    this.status = status;
  }
}

function getApiUrl(): string {
  const baseUrl = (import.meta.env.VITE_API_URL as string | undefined) ?? "";
  return `${baseUrl}/api/`;
}

const API_URL = getApiUrl();

function buildEndpointUrl(endpoint: string): string {
  let path = endpoint;
  let queryString = "";
  if (endpoint.includes("?")) {
    const parts = endpoint.split("?");
    path = parts[0];
    queryString = "?" + parts.slice(1).join("?");
  }
  const normalizedPath = path.replace(/^\/+/, "").replace(/\/$/, "");
  return normalizedPath
    ? `${API_URL}${normalizedPath}/${queryString}`
    : `${API_URL}${queryString}`;
}

function buildRequestSignal(
  callerSignal?: AbortSignal | null,
  timeoutMs = API_TIMEOUT_MS,
): AbortSignal {
  const timeoutSignal = AbortSignal.timeout(timeoutMs);
  return callerSignal
    ? AbortSignal.any([callerSignal, timeoutSignal])
    : timeoutSignal;
}

function isAbortLikeError(error: unknown): boolean {
  return (
    error instanceof DOMException &&
    (error.name === "TimeoutError" || error.name === "AbortError")
  );
}

async function fetchApi<T>(
  endpoint: string,
  options: RequestInit = {},
  maxRetries = API_RETRY_ATTEMPTS,
): Promise<ApiResponse<T>> {
  const url = buildEndpointUrl(endpoint);
  let lastError: unknown;

  for (let attempt = 0; attempt < maxRetries; attempt++) {
    try {
      const response = await fetch(url, {
        ...options,
        signal: buildRequestSignal(options.signal),
        headers: {
          ...DEFAULT_HEADERS,
          ...options.headers,
        },
      });

      if (!response.ok) {
        let errorMessage = `HTTP ${response.status}: ${response.statusText}`;
        try {
          const errorBody = await response.text();
          if (errorBody) {
            errorMessage += ` - ${errorBody}`;
          }
        } catch {
          // Preserve status line if reading response body fails
        }

        return {
          data: null,
          error: errorMessage,
          status: response.status,
        };
      }

      const rawData = (await response.json()) as Record<string, unknown> | null;
      let data: T;
      if (rawData && typeof rawData === "object" && "results" in rawData) {
        data = rawData.results as T;
      } else if (rawData && typeof rawData === "object" && "data" in rawData) {
        data = rawData.data as T;
      } else {
        data = rawData as T;
      }

      return {
        data,
        error: null,
        status: response.status,
      };
    } catch (error) {
      lastError = error;

      // Stop immediately if the caller explicitly aborted the request
      if (options.signal?.aborted) {
        break;
      }

      if (attempt < maxRetries - 1) {
        const delay = Math.pow(2, attempt) * API_RETRY_BACKOFF_BASE_MS;
        await new Promise((resolve) => setTimeout(resolve, delay));
      }
    }
  }

  let errorMessage = "An unknown error occurred";
  if (isAbortLikeError(lastError) && (lastError as DOMException).name === "TimeoutError") {
    errorMessage = "Request timed out - please try again";
  } else if (lastError instanceof TypeError && lastError.message.includes("fetch")) {
    errorMessage = "Network error - please check your connection";
  } else if (lastError instanceof Error) {
    errorMessage = lastError.message;
  }

  return {
    data: null,
    error: errorMessage,
    status: lastError instanceof ApiError ? lastError.status : 0,
  };
}

function parseContentDispositionFilename(
  header: string | null,
  fallback = "resume.pdf",
): string {
  if (!header) {
    return fallback;
  }
  const utf8Match = /filename\*=UTF-8''([^;\n]+)/i.exec(header);
  if (utf8Match?.[1]) {
    try {
      return decodeURIComponent(utf8Match[1].trim());
    } catch {
      return utf8Match[1].trim();
    }
  }
  const quotedMatch = /filename="([^"]+)"/i.exec(header);
  if (quotedMatch?.[1]) {
    return quotedMatch[1].trim();
  }
  const bareMatch = /filename=([^;\n]+)/i.exec(header);
  if (bareMatch?.[1]) {
    return bareMatch[1].trim();
  }
  return fallback;
}

async function fetchBlobWithMeta(
  endpoint: string,
  options: RequestInit = {},
): Promise<{ blob: Blob; filename: string }> {
  const url = buildEndpointUrl(endpoint);
  const response = await fetch(url, {
    ...options,
    signal: buildRequestSignal(options.signal),
    headers: {
      ...options.headers,
    },
  });

  if (!response.ok) {
    const errorBody = await response.text();
    throw new ApiError(
      `HTTP error! Status: ${response.status}, Message: ${errorBody}`,
      response.status,
    );
  }

  const filename = parseContentDispositionFilename(
    response.headers.get("content-disposition"),
  );
  const blob = await response.blob();
  return { blob, filename };
}

const apiService = {
  baseUrl: API_URL,

  info: {
    get: (): Promise<ApiResponse<Info[]>> => fetchApi<Info[]>("info"),
  },

  resume: {
    view: async (): Promise<Blob> => {
      try {
        const { blob } = await fetchBlobWithMeta("resume/view");
        return blob;
      } catch (error) {
        throw new Error("Failed to load resume for viewing. Please try again.", {
          cause: error,
        });
      }
    },

    download: async (): Promise<{ blob: Blob; filename: string }> => {
      try {
        return await fetchBlobWithMeta("resume/download");
      } catch (error) {
        throw new Error("Failed to download resume. Please try again.", {
          cause: error,
        });
      }
    },

    status: (): Promise<ApiResponse<unknown>> => fetchApi<unknown>("resume/status"),
  },

  blog: {
    getAll: (
      params?: Record<string, string | number | boolean>,
    ): Promise<ApiResponse<BlogPost[]>> => {
      const searchParams = new URLSearchParams();
      if (params) {
        Object.entries(params).forEach(([key, value]) =>
          searchParams.append(key, String(value)),
        );
      }
      const queryString = searchParams.toString()
        ? `?${searchParams.toString()}`
        : "";
      return fetchApi<BlogPost[]>(`post${queryString}`);
    },
    getTags: (): Promise<ApiResponse<string[]>> =>
      fetchApi<string[]>("post/tags"),
    getOne: (id: string): Promise<ApiResponse<BlogPost>> =>
      fetchApi<BlogPost>(`post/${encodeURIComponent(id)}`),
    getPreview: (
      id: string,
      token: string | null = null,
    ): Promise<ApiResponse<BlogPost>> => {
      const encodedId = encodeURIComponent(id);
      const url = token
        ? `post-preview/${encodedId}?token=${encodeURIComponent(token)}`
        : `post-preview/${encodedId}`;
      return fetchApi<BlogPost>(url);
    },
  },

  projects: {
    getAll: (
      params?: Record<string, string | number | boolean>,
    ): Promise<ApiResponse<Project[]>> => {
      const searchParams = new URLSearchParams();
      if (params) {
        Object.entries(params).forEach(([key, value]) =>
          searchParams.append(key, String(value)),
        );
      }
      const queryString = searchParams.toString()
        ? `?${searchParams.toString()}`
        : "?all=true";
      return fetchApi<Project[]>(`projects${queryString}`);
    },
    getOne: (id: string): Promise<ApiResponse<Project>> =>
      fetchApi<Project>(`projects/${encodeURIComponent(id)}`),
  },

  contact: {
    send: async (formData: ContactForm) => {
      try {
        const response = await fetch(`${API_URL}contact/`, {
          method: "POST",
          signal: AbortSignal.timeout(API_TIMEOUT_MS),
          headers: DEFAULT_HEADERS,
          body: JSON.stringify(formData),
        });

        let data: { detail?: string; error?: string } | null = null;
        try {
          data = (await response.json()) as { detail?: string; error?: string };
        } catch {
          data = null;
        }

        if (!response.ok) {
          const errorMessage =
            data?.detail ??
            data?.error ??
            `HTTP ${response.status}: ${response.statusText}`;
          return { error: errorMessage };
        }

        return { data: data ?? { status: "success" } };
      } catch (error) {
        const errorMessage =
          isAbortLikeError(error) && (error as DOMException).name === "TimeoutError"
            ? "Request timed out. Please try again."
            : error instanceof Error
              ? error.message
              : "Network error occurred";
        return { error: errorMessage };
      }
    },
  },

  cards: {
    getAll: (
      params?: Record<string, string | number | boolean>,
    ): Promise<ApiResponse<Card[]>> => {
      const searchParams = new URLSearchParams();
      if (params) {
        Object.entries(params).forEach(([key, value]) =>
          searchParams.append(key, String(value)),
        );
      }
      const queryString = searchParams.toString()
        ? `?${searchParams.toString()}`
        : "";
      return fetchApi<Card[]>(`cards${queryString}`);
    },
  },

  utils: {
    testConnection: async (): Promise<boolean> => {
      try {
        const response = await fetch(API_URL, {
          method: "HEAD",
          signal: AbortSignal.timeout(API_TIMEOUT_MS),
        });
        return response.ok;
      } catch {
        return false;
      }
    },

    getHealth: (): Promise<ApiResponse<unknown>> =>
      fetchApi<unknown>("../health"),
  },
};

export default apiService;
