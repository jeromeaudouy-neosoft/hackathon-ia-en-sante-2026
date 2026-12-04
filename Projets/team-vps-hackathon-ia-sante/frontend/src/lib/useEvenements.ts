"use client";

import { useEffect, useRef } from "react";

import { API_URL } from "@/lib/api";
import { type Evenement, type EvenementType, parseEvenement } from "@/lib/evenements";

export type EvenementHandlers = Partial<Record<EvenementType, (event: Evenement) => void>> & {
  /** The stream is back after a cut: events may have been missed, reload what depends on them. */
  onReconnect?: () => void;
};

const RECONNECT_DELAY_MS = 2000;

// One EventSource for the whole page, shared by every component that listens.
type Listener = { current: EvenementHandlers };
const listeners = new Set<Listener>();
let source: EventSource | null = null;
let retry: ReturnType<typeof setTimeout> | undefined;
let openedOnce = false;

function connect(): void {
  retry = undefined;
  const stream = new EventSource(`${API_URL}/api/evenements`);
  source = stream;
  stream.onopen = () => {
    if (openedOnce) listeners.forEach((listener) => listener.current.onReconnect?.());
    openedOnce = true;
  };
  stream.onmessage = (message: MessageEvent<string>) => {
    const event = parseEvenement(message.data);
    if (event) listeners.forEach((listener) => listener.current[event.type]?.(event));
  };
  stream.onerror = () => {
    // A stream that is only cut is retried by the browser; a closed one is reopened here.
    if (stream.readyState !== EventSource.CLOSED) return;
    source = null;
    retry = setTimeout(connect, RECONNECT_DELAY_MS);
  };
}

function disconnect(): void {
  clearTimeout(retry);
  retry = undefined;
  source?.close();
  source = null;
  openedOnce = false;
}

/**
 * Subscribes to the ward's real-time events (GET /api/evenements): one callback per event
 * type, and `onReconnect` when the stream comes back after a cut. The connection is shared
 * by every caller, opened by the first one and closed with the last one.
 */
export function useEvenements(handlers: EvenementHandlers): void {
  const latest = useRef(handlers);
  useEffect(() => {
    latest.current = handlers;
  });

  useEffect(() => {
    listeners.add(latest);
    if (!source && retry === undefined) connect();
    return () => {
      listeners.delete(latest);
      if (listeners.size === 0) disconnect();
    };
  }, []);
}
