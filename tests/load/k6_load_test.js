/**
 * k6 Load Test for DocuMind RAG API
 *
 * Run with:
 *   k6 run tests/load/k6_load_test.js
 *
 * With custom options:
 *   k6 run tests/load/k6_load_test.js --env BASE_URL=http://localhost:8000
 *
 * Scenarios:
 *   - smoke:   1 user, 30s  — verify endpoints work under load tooling
 *   - load:    10 users ramp up over 2 min — normal traffic pattern
 *   - stress:  30 users ramp up — find breaking point
 */

import http from "k6/http";
import { check, sleep, group } from "k6";
import { Rate, Trend } from "k6/metrics";

// Custom metrics
const chatLatency = new Trend("chat_latency", true);
const chatErrorRate = new Rate("chat_errors");
const healthLatency = new Trend("health_latency", true);

const BASE_URL = __ENV.BASE_URL || "http://localhost:8000";

const QUESTIONS = [
  "What are the key financial highlights?",
  "Summarize the main findings of the document.",
  "What risks are mentioned in the report?",
  "Explain the methodology used in the study.",
  "What are the conclusions and recommendations?",
];

// ---------------------------------------------------------------------------
// Scenarios
// ---------------------------------------------------------------------------

export const options = {
  scenarios: {
    smoke: {
      executor: "constant-vus",
      vus: 1,
      duration: "30s",
      tags: { scenario: "smoke" },
    },
    load: {
      executor: "ramping-vus",
      startVUs: 0,
      stages: [
        { duration: "30s", target: 5 },
        { duration: "1m", target: 10 },
        { duration: "30s", target: 0 },
      ],
      startTime: "35s", // start after smoke
      tags: { scenario: "load" },
    },
    stress: {
      executor: "ramping-vus",
      startVUs: 0,
      stages: [
        { duration: "30s", target: 10 },
        { duration: "1m", target: 30 },
        { duration: "30s", target: 0 },
      ],
      startTime: "2m40s", // start after load
      tags: { scenario: "stress" },
    },
  },
  thresholds: {
    // Health endpoint should be fast
    health_latency: ["p(95)<500", "p(99)<1000"],
    // Chat can be slow (LLM calls) but not TOO slow
    chat_latency: ["p(95)<30000", "p(99)<60000"],
    // Chat error rate should be low
    chat_errors: ["rate<0.1"],
    // Overall HTTP failures
    http_req_failed: ["rate<0.15"],
  },
};

// ---------------------------------------------------------------------------
// Test functions
// ---------------------------------------------------------------------------

function testHealth() {
  const res = http.get(`${BASE_URL}/api/health`);
  healthLatency.add(res.timings.duration);
  check(res, {
    "health status 200": (r) => r.status === 200,
    "health body has ok": (r) => JSON.parse(r.body).ok === true,
  });
}

function testListDocuments() {
  const res = http.get(`${BASE_URL}/api/v1/documents`);
  check(res, {
    "documents status 200": (r) => r.status === 200,
    "documents has array": (r) => JSON.parse(r.body).documents !== undefined,
  });
}

function testChat() {
  const question = QUESTIONS[Math.floor(Math.random() * QUESTIONS.length)];
  const payload = JSON.stringify({ question: question });
  const params = { headers: { "Content-Type": "application/json" } };

  const res = http.post(`${BASE_URL}/api/v1/chat`, payload, params);
  chatLatency.add(res.timings.duration);
  const passed = check(res, {
    "chat status 200": (r) => r.status === 200,
    "chat has answer": (r) => {
      try {
        return JSON.parse(r.body).answer !== undefined;
      } catch {
        return false;
      }
    },
  });
  chatErrorRate.add(!passed);
}

function testSuggestions() {
  const payload = JSON.stringify({});
  const params = { headers: { "Content-Type": "application/json" } };

  const res = http.post(`${BASE_URL}/api/v1/suggestions`, payload, params);
  check(res, {
    "suggestions status 200": (r) => r.status === 200,
  });
}

// ---------------------------------------------------------------------------
// Main VU function
// ---------------------------------------------------------------------------

export default function () {
  group("Health Check", () => {
    testHealth();
  });

  sleep(1);

  group("Documents", () => {
    testListDocuments();
  });

  sleep(1);

  group("Chat", () => {
    testChat();
  });

  sleep(2);

  group("Suggestions", () => {
    testSuggestions();
  });

  sleep(1);
}

// ---------------------------------------------------------------------------
// Summary
// ---------------------------------------------------------------------------

export function handleSummary(data) {
  const summary = {
    timestamp: new Date().toISOString(),
    scenarios: Object.keys(options.scenarios),
    thresholds: {},
    metrics: {},
  };

  // Extract threshold results
  for (const [name, thresholds] of Object.entries(data.root_group?.checks || {})) {
    summary.thresholds[name] = thresholds;
  }

  // Extract key metrics
  const metrics = ["http_req_duration", "chat_latency", "health_latency", "http_req_failed", "chat_errors"];
  for (const m of metrics) {
    if (data.metrics[m]) {
      summary.metrics[m] = data.metrics[m].values;
    }
  }

  return {
    stdout: textSummary(data, { indent: " ", enableColors: true }),
    "results/k6_summary.json": JSON.stringify(summary, null, 2),
  };
}

// k6 built-in text summary
import { textSummary } from "https://jslib.k6.io/k6-summary/0.1.0/index.js";
