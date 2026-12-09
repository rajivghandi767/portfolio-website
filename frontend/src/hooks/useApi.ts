import { useState, useEffect, useRef, useCallback } from "react";
import { API_CACHE_TTL_MS } from "../constants";
import { ApiResponse } from "../types";

const apiCache: Record<string, { data: unknown; timestamp: number }> = {};
const inFlightRequests: Record<
  string,
  Promise<ApiResponse<unknown>> | undefined
> = {};
const DEFAULT_CACHE_TTL = import.meta.env.DEV ? 0 : API_CACHE_TTL_MS;

function useApi<T>(
  apiCall: () => Promise<ApiResponse<T>>,
  dependencies: React.DependencyList = [],
  cacheKey?: string,
  cacheTTL: number = DEFAULT_CACHE_TTL,
) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  const apiCallRef = useRef(apiCall);
  const isMountedRef = useRef(true);
  const requestIdRef = useRef(0);

  useEffect(() => {
    apiCallRef.current = apiCall;
  }, [apiCall]);

  useEffect(() => {
    isMountedRef.current = true;
    return () => {
      isMountedRef.current = false;
    };
  }, []);

  const fetchData = useCallback(
    async (skipCache = false) => {
      const requestId = ++requestIdRef.current;
      setIsLoading(true);
      setError(null);

      if (cacheKey && !skipCache) {
        const cached = apiCache[cacheKey];
        if (cached && Date.now() - cached.timestamp < cacheTTL) {
          if (isMountedRef.current && requestIdRef.current === requestId) {
            setData(cached.data as T);
            setIsLoading(false);
          }
          return;
        }
      }

      let ownedPromise: Promise<ApiResponse<T>> | null = null;
      try {
        let requestPromise: Promise<ApiResponse<T>>;
        if (cacheKey && !skipCache) {
          const existingInFlight = inFlightRequests[cacheKey] as
            | Promise<ApiResponse<T>>
            | undefined;
          if (existingInFlight) {
            requestPromise = existingInFlight;
          } else {
            ownedPromise = apiCallRef.current();
            requestPromise = ownedPromise;
            inFlightRequests[cacheKey] = ownedPromise;
          }
        } else {
          requestPromise = apiCallRef.current();
        }

        const result = await requestPromise;
        if (!isMountedRef.current || requestIdRef.current !== requestId) {
          return;
        }

        if (result.error) {
          throw new Error(result.error);
        }

        setData(result.data);
        if (cacheKey) {
          apiCache[cacheKey] = {
            data: result.data,
            timestamp: Date.now(),
          };
        }
      } catch (err) {
        if (!isMountedRef.current || requestIdRef.current !== requestId) {
          return;
        }
        if (import.meta.env.DEV) {
          console.error("Error in API call:", err);
        }
        setError(
          err instanceof Error ? err.message : "An unknown error occurred",
        );
      } finally {
        if (cacheKey && ownedPromise && inFlightRequests[cacheKey] === ownedPromise) {
          delete inFlightRequests[cacheKey];
        }
        if (isMountedRef.current && requestIdRef.current === requestId) {
          setIsLoading(false);
        }
      }
    },
    [cacheKey, cacheTTL],
  );

  useEffect(() => {
    void fetchData();
    // eslint-disable-next-line react-hooks/exhaustive-deps, @eslint-react/exhaustive-deps
  }, [...dependencies, fetchData]);

  return {
    data,
    error,
    isLoading,
    refetch: (skipCache = true) => fetchData(skipCache),
  };
}

export default useApi;
