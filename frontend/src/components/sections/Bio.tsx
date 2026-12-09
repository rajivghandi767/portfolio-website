import { useState, useEffect } from "react";
import {
  DEFAULT_PROFILE_PHOTO_SIZE,
  RESUME_FILENAME,
} from "../../constants";
import { Info } from "../../types";
import apiService from "../../services/api";
import useApi from "../../hooks/useApi";
import imageUtils from "../../utils/imageUtils";
import DataLoader from "../common/DataLoader";
import { Modal } from "../common/Modal";
import { Skeleton } from "../common/Skeleton";

const Bio = () => {
  const [isModalOpen, setIsModalOpen] = useState<boolean>(false);
  const [resumeError, setResumeError] = useState<string | null>(null);
  const [resumeUrl, setResumeUrl] = useState<string | null>(null);
  const [isDownloading, setIsDownloading] = useState<boolean>(false);
  const [isLoadingResume, setIsLoadingResume] = useState<boolean>(false);

  const {
    data: info,
    isLoading,
    error,
  } = useApi<Info[]>(() => apiService.info.get(), [], "info");

  useEffect(() => {
    return () => {
      if (resumeUrl) {
        URL.revokeObjectURL(resumeUrl);
      }
    };
  }, [resumeUrl]);

  const handleViewResume = async (): Promise<void> => {
    setIsLoadingResume(true);
    setResumeError(null);
    try {
      const blob = await apiService.resume.view();
      const url = URL.createObjectURL(blob);
      setResumeUrl(url);
      setIsModalOpen(true);
    } catch (err) {
      if (import.meta.env.DEV) {
        console.error("Error fetching resume:", err);
      }
      setResumeError(
        err instanceof Error ? err.message : "Failed to load resume preview",
      );
      setIsModalOpen(true);
    } finally {
      setIsLoadingResume(false);
    }
  };

  const handleCloseModal = (): void => {
    setIsModalOpen(false);
    if (resumeUrl) {
      URL.revokeObjectURL(resumeUrl);
      setResumeUrl(null);
    }
  };

  const handleDownload = async (): Promise<void> => {
    setIsDownloading(true);
    setResumeError(null);
    try {
      const blob = await apiService.resume.download();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = RESUME_FILENAME;
      document.body.appendChild(a);
      a.click();
      URL.revokeObjectURL(url);
      document.body.removeChild(a);
    } catch (err) {
      if (import.meta.env.DEV) {
        console.error("Error downloading resume:", err);
      }
      setResumeError("Failed to download resume. Please try again.");
    } finally {
      setIsDownloading(false);
    }
  };

  return (
    <>
      <DataLoader<Info>
        isLoading={isLoading}
        error={error}
        data={info}
        emptyMessage="Bio Coming Soon!"
        skeleton={
          <div className="mx-auto p-4 md:flex md:w-5/6 lg:w-7/12 items-center gap-6">
            <Skeleton className="w-44 h-44 rounded-full shrink-0 mx-auto md:mx-0" />
            <div className="w-full flex flex-col gap-4 mt-6 md:mt-0">
              <Skeleton className="h-8 w-48 mx-auto md:mx-0" />
              <div className="space-y-2">
                <Skeleton className="h-4 w-full" />
                <Skeleton className="h-4 w-full" />
                <Skeleton className="h-4 w-5/6" />
              </div>
              <Skeleton className="h-10 w-32 mt-2 mx-auto md:mx-0" />
            </div>
          </div>
        }
      >
        {(infoData) => {
          const bioInfo = infoData[0];

          const imageUrl = imageUtils.getImageUrl(
            bioInfo.profile_photo_url,
            "profile",
          );

          return (
            <div id="bio" className="mx-auto p-4 md:flex md:w-5/6 lg:w-7/12">
              <div className="flex justify-center mb-4 md:mb-0">
                <div className="w-44 h-44 rounded-full overflow-hidden shrink-0 grow-0 ring-4 ring-gray-200 dark:ring-neutral-800">
                  <img
                    src={imageUrl}
                    alt={`Profile photo of ${bioInfo.greeting || "user"}`}
                    className="object-cover object-top w-full h-full"
                    width={bioInfo.image_width || DEFAULT_PROFILE_PHOTO_SIZE}
                    height={bioInfo.image_height || DEFAULT_PROFILE_PHOTO_SIZE}
                    fetchPriority="high"
                    loading="eager"
                  />
                </div>
              </div>
              <div className="md:ml-6">
                <h1 className="text-xl font-semibold underline underline-offset-8 decoration-2">
                  {bioInfo.greeting || "Welcome"}
                </h1>
                <p className="pt-3 text-sm">
                  {bioInfo.bio || "Bio information not available"}
                </p>
                <div className="mt-4 text-center md:text-left">
                  <button
                    type="button"
                    onClick={() => {
                      void handleViewResume();
                    }}
                    disabled={isLoadingResume}
                    className="inline-flex items-center justify-center bg-brand-light dark:bg-brand-dark text-bg-light dark:text-bg-dark hover:bg-neutral-800 dark:hover:bg-gray-200 transition-colors duration-200 px-4 py-2 text-sm rounded-md disabled:opacity-50 disabled:cursor-not-allowed"
                  >
                    {isLoadingResume ? "Loading..." : "View Resume"}
                  </button>
                </div>
              </div>
            </div>
          );
        }}
      </DataLoader>

      <Modal
        isOpen={isModalOpen}
        onClose={handleCloseModal}
        title="Rajiv Wallace Resume"
        maxWidth="4xl"
        panelClassName="h-[90vh]"
        contentClassName="p-0 overflow-hidden flex-1 min-h-0"
      >
        {isLoadingResume ? (
          <div className="h-full flex flex-col items-center justify-center p-8 gap-4">
            <Skeleton className="w-full h-12" />
            <Skeleton className="w-full grow" />
          </div>
        ) : resumeError ? (
          <div className="h-full flex items-center justify-center p-4 text-center">
            <div
              role="alert"
              className="bg-red-50 dark:bg-red-900/20 text-red-800 dark:text-red-300 p-4 rounded-lg border border-red-200 dark:border-red-900"
            >
              {resumeError}
            </div>
          </div>
        ) : resumeUrl ? (
          <object
            data={resumeUrl}
            type="application/pdf"
            className="w-full h-full border-0"
          >
            <div className="flex flex-col items-center justify-center h-full p-4 text-center">
              <p className="mb-4">
                Your browser does not support inline PDF viewing.
              </p>
              <button
                type="button"
                onClick={() => {
                  void handleDownload();
                }}
                disabled={isDownloading}
                className="inline-flex items-center justify-center bg-brand-light dark:bg-brand-dark text-bg-light dark:text-bg-dark hover:bg-neutral-800 dark:hover:bg-gray-200 transition-colors duration-200 px-4 py-2 text-sm rounded-md disabled:opacity-50"
              >
                {isDownloading ? "Downloading..." : "Download PDF"}
              </button>
            </div>
          </object>
        ) : (
          <div className="h-full flex items-center justify-center">
            <p>Could not load resume preview.</p>
          </div>
        )}
      </Modal>
    </>
  );
};

export default Bio;
