import { useCallback } from "react";
import { useDropzone } from "react-dropzone";
import { Upload, FileUp } from "lucide-react";
import clsx from "clsx";
import { LoadingSpinner } from "../common/LoadingSpinner";

interface Props {
  onUpload: (file: File) => void;
  uploading: boolean;
}

export function UploadDropzone({ onUpload, uploading }: Props) {
  const onDrop = useCallback(
    (accepted: File[]) => {
      if (accepted.length > 0) onUpload(accepted[0]);
    },
    [onUpload]
  );

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      "application/pdf": [".pdf"],
      "text/plain": [".txt"],
      "text/markdown": [".md"],
    },
    multiple: false,
    disabled: uploading,
  });

  return (
    <div
      {...getRootProps()}
      className={clsx(
        "panel-glass border-2 border-dashed rounded-3xl p-8 sm:p-10 text-center cursor-pointer transition-all",
        isDragActive
          ? "border-primary-500 bg-primary-50/80 dark:bg-primary-950/30"
          : "border-slate-300/80 dark:border-slate-700 hover:border-primary-400 hover:bg-white/80 dark:hover:bg-slate-900/70",
        uploading && "pointer-events-none opacity-65"
      )}
    >
      <input {...getInputProps()} />
      {uploading ? (
        <div className="flex flex-col items-center gap-2.5">
          <LoadingSpinner className="w-8 h-8" />
          <p className="text-sm text-slate-600 dark:text-slate-300">
            Uploading and indexing your file...
          </p>
        </div>
      ) : isDragActive ? (
        <div className="flex flex-col items-center gap-2.5">
          <FileUp size={34} className="text-primary-500" />
          <p className="text-sm text-primary-700 dark:text-primary-300 font-semibold">
            Drop your file to ingest instantly
          </p>
        </div>
      ) : (
        <div className="flex flex-col items-center gap-2.5">
          <Upload size={34} className="text-slate-400" />
          <p className="text-sm text-slate-600 dark:text-slate-300">
            <span className="font-semibold text-primary-700 dark:text-primary-300">
              Click to upload
            </span>{" "}
            or drag and drop
          </p>
          <p className="text-xs text-slate-400">PDF, TXT, or MD • Single file</p>
        </div>
      )}
    </div>
  );
}
