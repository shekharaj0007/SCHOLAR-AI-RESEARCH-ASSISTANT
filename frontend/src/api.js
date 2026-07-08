import axios from "axios";
import { API_BASE } from "./config";

const client = axios.create({
  baseURL: API_BASE,
});

export const listPapers = () => client.get("/papers").then((r) => r.data);

export const uploadPaper = (file) => {
  const form = new FormData();
  form.append("file", file);
  return client
    .post("/papers/upload", form, {
      headers: { "Content-Type": "multipart/form-data" },
    })
    .then((r) => r.data);
};

export const getPaper = (id) => client.get(`/papers/${id}`).then((r) => r.data);

export const summarizePaper = (id) =>
  client.post(`/papers/${id}/summarize`).then((r) => r.data);

export const extractCitations = (id) =>
  client.post(`/papers/${id}/citations`).then((r) => r.data);

export const askQuestion = (id, question, history, useRag = true) =>
  client
    .post(`/papers/${id}/ask`, { question, history, use_rag: useRag })
    .then((r) => r.data);

export const deletePaper = (id) => client.delete(`/papers/${id}`).then((r) => r.data);

export const indexPaper = (id) =>
  client.post(`/papers/${id}/index`).then((r) => r.data);

export const searchLiterature = (query, maxResults = 10) =>
  client.post("/literature/search", { query, max_results: maxResults }).then((r) => r.data);

export const importArxiv = (arxivId) =>
  client.post("/literature/import-arxiv", { arxiv_id: arxivId }).then((r) => r.data);

export const analyzeGaps = (paperIds, focus = "") =>
  client.post("/research/gaps", { paper_ids: paperIds, focus }).then((r) => r.data);

export const generateHypotheses = (paperIds, topic, requireApproval = false) =>
  client
    .post("/research/hypotheses", {
      paper_ids: paperIds,
      topic,
      require_approval: requireApproval,
    })
    .then((r) => r.data);

export const synthesizeLiterature = (paperIds) =>
  client.post("/research/synthesize", { paper_ids: paperIds }).then((r) => r.data);

export const getMemory = (kind) =>
  client.get("/memory", { params: kind ? { kind } : {} }).then((r) => r.data);

export const getAuditLog = () => client.get("/audit").then((r) => r.data);

export const getHealth = () => client.get("/health").then((r) => r.data);
