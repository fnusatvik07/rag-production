import { useEffect, useMemo, useState } from "react";
import {
  ArrowUp,
  ChevronLeft,
  ChevronRight,
  AlertTriangle,
  ExternalLink,
  FileSearch,
  Maximize2,
} from "lucide-react";
import type { DocumentMeta, Source } from "../../types";

interface Props {
  source: Source | null;
  sources: Source[];
  documents: DocumentMeta[];
  widthPercent: number;
  onToggleExpand: () => void;
  onSourceChange: (source: Source) => void;
}

function sourceKey(source: Source): string {
  return `${source.doc_id}:${source.page}:${source.chunk_index}`;
}

function searchPhraseFromChunk(text: string): string {
  const words = text.replace(/\s+/g, " ").trim().split(" ").filter(Boolean);
  return words.slice(0, 16).join(" ");
}

function buildDirectPdfUrl(milvusDocId: string, page: number): string {
  return `/api/documents/by-doc-id/${milvusDocId}/file#page=${Math.max(page, 1)}&zoom=125`;
}

function buildPdfJsViewerUrl(fileEndpoint: string, page: number, searchText: string): string {
  const backendOrigin = `${window.location.protocol}//${window.location.hostname}:8000`;
  const absoluteFileUrl = `${backendOrigin}${fileEndpoint}`;
  const base = `https://mozilla.github.io/pdf.js/web/viewer.html?file=${encodeURIComponent(
    absoluteFileUrl
  )}`;
  return `${base}#page=${Math.max(page, 1)}&zoom=page-width&search=${encodeURIComponent(
    searchText
  )}`;
}

export function PdfPreviewPane({
  source,
  sources,
  documents,
  widthPercent,
  onToggleExpand,
  onSourceChange,
}: Props) {
  const [viewPage, setViewPage] = useState<number>(1);
  const [blobUrl, setBlobUrl] = useState<string | null>(null);
  const [loadingPdf, setLoadingPdf] = useState(false);
  const [pdfError, setPdfError] = useState<string | null>(null);
  const safeDocId = source?.doc_id ?? "";
  const safePage = source ? Math.max(viewPage, 1) : 1;
  const safeText = source?.text ?? "";
  const activeSearch = searchPhraseFromChunk(safeText);
  const fileEndpoint = source ? `/api/documents/by-doc-id/${safeDocId}/file` : "";
  const viewerUrl = useMemo(() => {
    if (!source) return "";
    return buildPdfJsViewerUrl(fileEndpoint, safePage, activeSearch);
  }, [source, fileEndpoint, safePage, activeSearch]);

  useEffect(() => {
    if (!source) {
      setViewPage(1);
      return;
    }
    setViewPage(Math.max(source.page, 1));
  }, [source]);

  useEffect(() => {
    let cancelled = false;
    let objectUrl: string | null = null;

    if (!source || !fileEndpoint) {
      setBlobUrl(null);
      setLoadingPdf(false);
      setPdfError(null);
      return () => {
        cancelled = true;
      };
    }

    async function loadPdfBlob() {
      setLoadingPdf(true);
      setPdfError(null);
      try {
        const res = await fetch(fileEndpoint);
        if (!res.ok) throw new Error(`Failed to load PDF (${res.status})`);
        const blob = await res.blob();
        if (!blob.type.includes("pdf")) throw new Error("Source file is not a PDF.");
        objectUrl = URL.createObjectURL(blob);
        if (!cancelled) setBlobUrl(objectUrl);
      } catch (err) {
        if (!cancelled) {
          setBlobUrl(null);
          setPdfError(err instanceof Error ? err.message : "Failed to load PDF.");
        }
      } finally {
        if (!cancelled) setLoadingPdf(false);
      }
    }

    loadPdfBlob();

    return () => {
      cancelled = true;
      if (objectUrl) URL.revokeObjectURL(objectUrl);
    };
  }, [source, fileEndpoint]);

  if (!source) {
    return (
      <aside
        className="hidden md:flex border-l border-slate-200 dark:border-slate-700/70 p-3"
        style={{ width: `${widthPercent}%`, minWidth: "320px" }}
      >
        <div className="bg-white dark:bg-white/[0.03] border border-slate-200 dark:border-white/[0.08] rounded-2xl w-full h-full flex items-center justify-center text-center px-6">
          <div>
            <FileSearch size={28} className="mx-auto text-slate-400 dark:text-slate-500 mb-3" />
            <p className="text-sm font-semibold text-slate-800 dark:text-slate-200">
              Source preview appears here
            </p>
            <p className="text-xs text-slate-600 dark:text-slate-400 mt-1">
              Ask a question and open a citation to view the referenced PDF page.
            </p>
          </div>
        </div>
      </aside>
    );
  }

  const activeIndex = Math.max(
    0,
    sources.findIndex((s) => sourceKey(s) === sourceKey(source))
  );
  const doc = documents.find((d) => d.doc_id === source.doc_id);
  const directPdfUrl = buildDirectPdfUrl(source.doc_id, viewPage);
  const viewerSrc =
    blobUrl && source
      ? `${blobUrl}#page=${Math.max(viewPage, 1)}${
          activeSearch ? `&search=${encodeURIComponent(activeSearch)}` : ""
        }`
      : viewerUrl;

  return (
    <aside
      className="hidden md:flex border-l border-slate-200 dark:border-slate-700/70 p-3"
      style={{ width: `${widthPercent}%`, minWidth: "320px" }}
    >
      <div className="bg-white dark:bg-white/[0.03] border border-slate-200 dark:border-white/[0.08] rounded-2xl w-full h-full flex flex-col min-h-0 overflow-hidden">
        <div className="px-4 py-3 border-b border-slate-200/90 dark:border-slate-700/70">
          <div className="flex items-start justify-between gap-2">
            <div className="min-w-0">
              <p className="text-xs font-semibold uppercase tracking-[0.14em] text-slate-500 dark:text-slate-400">
                Source Viewer
              </p>
              <p className="text-sm font-semibold text-slate-900 dark:text-slate-100 mt-1 truncate">
                {doc?.original_name ?? source.source}
              </p>
              <p className="text-xs text-slate-600 dark:text-slate-400">
                Page {viewPage} • Chunk {activeIndex + 1}/{Math.max(sources.length, 1)}
              </p>
            </div>
            <div className="flex items-center gap-1">
              <button
                type="button"
                onClick={onToggleExpand}
                className="inline-flex items-center gap-1 text-xs px-2 py-1 rounded-lg border border-slate-300 dark:border-slate-600 text-slate-700 dark:text-slate-200 hover:border-primary-400"
                title="Toggle wider PDF panel"
              >
                <Maximize2 size={12} />
                Wider
              </button>
              <button
                type="button"
                onClick={() => setViewPage(1)}
                className="inline-flex items-center gap-1 text-xs px-2 py-1 rounded-lg border border-slate-300 dark:border-slate-600 text-slate-700 dark:text-slate-200 hover:border-primary-400"
                title="Go to top of document"
              >
                <ArrowUp size={12} />
                Top
              </button>
              <a
                href={directPdfUrl}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1 text-xs px-2 py-1 rounded-lg border border-slate-300 dark:border-slate-600 text-slate-700 dark:text-slate-200 hover:border-primary-400"
                title="Open direct PDF"
              >
                <ExternalLink size={12} />
              </a>
            </div>
          </div>

          {sources.length > 1 && (
            <div className="mt-2 flex items-center gap-1.5">
              <button
                type="button"
                onClick={() => onSourceChange(sources[Math.max(0, activeIndex - 1)])}
                disabled={activeIndex <= 0}
                className="inline-flex items-center gap-1 text-xs px-2 py-1 rounded-lg border border-slate-300 dark:border-slate-600 text-slate-700 dark:text-slate-200 disabled:opacity-40"
                title="Previous retrieved chunk"
              >
                <ChevronLeft size={12} />
                Prev
              </button>
              <button
                type="button"
                onClick={() => onSourceChange(sources[Math.min(sources.length - 1, activeIndex + 1)])}
                disabled={activeIndex >= sources.length - 1}
                className="inline-flex items-center gap-1 text-xs px-2 py-1 rounded-lg border border-slate-300 dark:border-slate-600 text-slate-700 dark:text-slate-200 disabled:opacity-40"
                title="Next retrieved chunk"
              >
                Next
                <ChevronRight size={12} />
              </button>
            </div>
          )}
        </div>

        <div className="flex-1 min-h-0 bg-slate-100/70 dark:bg-slate-950/40 relative">
          {loadingPdf && (
            <div className="absolute inset-0 flex items-center justify-center text-xs text-slate-600 dark:text-slate-300">
              Loading PDF...
            </div>
          )}
          {!loadingPdf && blobUrl && (
            <iframe
              title={`Source PDF: ${doc?.original_name ?? source.source}`}
              src={viewerSrc}
              className="w-full h-full border-0"
            />
          )}
          {!loadingPdf && !blobUrl && (
            <div className="h-full flex items-center justify-center px-6">
              <div className="text-center">
                <AlertTriangle size={20} className="mx-auto text-amber-500 mb-2" />
                <p className="text-sm font-semibold text-slate-800 dark:text-slate-100">
                  PDF preview unavailable
                </p>
                <p className="text-xs text-slate-600 dark:text-slate-400 mt-1">
                  {pdfError ?? "Could not load the document in viewer."}
                </p>
                <a
                  href={directPdfUrl}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-1 mt-3 text-xs text-primary-700 dark:text-primary-300 hover:underline"
                >
                  Open PDF directly
                  <ExternalLink size={12} />
                </a>
              </div>
            </div>
          )}
        </div>
      </div>
    </aside>
  );
}
