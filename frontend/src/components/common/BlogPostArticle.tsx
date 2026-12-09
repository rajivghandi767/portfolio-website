import { useState } from "react";
import { Link } from "react-router-dom";
import { ArrowLeft, Calendar, User } from "./Icons";
import { BlogPost } from "../../types";
import imageUtils from "../../utils/imageUtils";
import { formatPostDate } from "../../utils/dateUtils";
import DataLoader from "./DataLoader";
import { Modal } from "./Modal";
import { SafeHtml } from "./SafeHtml";

interface BlogPostArticleProps {
  post: BlogPost | null;
  isLoading: boolean;
  error: string | null;
  emptyMessage: string;
  isPreview?: boolean;
}

export const BlogPostArticle = ({
  post,
  isLoading,
  error,
  emptyMessage,
  isPreview = false,
}: BlogPostArticleProps) => {
  const [lightboxImage, setLightboxImage] = useState<string | null>(null);
  const postArray = post ? [post] : [];

  return (
    <div className="max-w-3xl mx-auto pt-6 pb-2 px-4">
      <div className="flex justify-between items-center mb-6">
        <Link
          to="/blog"
          className="flex items-center gap-2 hover:text-neutral-500 dark:hover:text-neutral-400 transition-colors"
        >
          <ArrowLeft size={18} />
          <span>Back to All Posts</span>
        </Link>
      </div>

      <DataLoader<BlogPost>
        isLoading={isLoading}
        error={error}
        data={postArray}
        emptyMessage={emptyMessage}
      >
        {(posts) => {
          const singlePost = posts[0];
          const formattedDate = formatPostDate(
            singlePost.publish_date || singlePost.created_on,
            "long",
          );

          return (
            <article className="bg-bg-light dark:bg-bg-dark text-brand-light dark:text-brand-dark border-2 border-gray-200 dark:border-neutral-800 rounded-lg shadow-sm p-6 relative">
              {isPreview && (
                <div className="absolute top-4 right-4 bg-yellow-100 text-yellow-800 text-xs font-bold px-2 py-1 rounded">
                  DRAFT PREVIEW
                </div>
              )}

              <h1
                className={
                  isPreview
                    ? "text-3xl font-semibold mb-6 pr-24"
                    : "text-3xl font-semibold mb-6"
                }
              >
                {singlePost.title}
              </h1>

              <div className="flex flex-wrap gap-4 items-center text-sm mb-8 text-gray-600 dark:text-gray-400">
                {singlePost.author && (
                  <div className="flex items-center gap-1">
                    <User size={14} />
                    <span>{singlePost.author}</span>
                  </div>
                )}
                {formattedDate && (
                  <div className="flex items-center gap-1">
                    <Calendar size={14} />
                    <time dateTime={formattedDate.iso}>
                      {formattedDate.display}
                    </time>
                  </div>
                )}
              </div>

              {singlePost.image_url && (
                <button
                  type="button"
                  className="mb-8 w-full flex justify-center cursor-pointer bg-transparent border-0 p-0"
                  onClick={() =>
                    setLightboxImage(
                      imageUtils.getImageUrl(singlePost.image_url, "blogPost"),
                    )
                  }
                  aria-label="Expand blog post cover image"
                >
                  <img
                    src={imageUtils.getImageUrl(singlePost.image_url, "blogPost")}
                    alt={singlePost.title || "Blog post image"}
                    width={singlePost.image_width}
                    height={singlePost.image_height}
                    className="max-w-full h-auto max-h-[70vh] object-contain rounded-lg"
                  />
                </button>
              )}

              <SafeHtml
                className="prose max-w-none dark:prose-invert prose-a:break-words prose-img:cursor-pointer"
                html={singlePost.body}
                openExternalLinksInNewTab
                onClick={(e) => {
                  if (e.target instanceof HTMLImageElement) {
                    setLightboxImage(e.target.src);
                  }
                }}
              />

              {singlePost.tags && singlePost.tags.length > 0 && (
                <div className="mt-12 pt-6 border-t border-gray-200 dark:border-neutral-800">
                  <h2 className="text-sm font-semibold mb-3">Tags:</h2>
                  <div className={isPreview ? "flex flex-wrap gap-2" : "flex flex-wrap gap-2 mb-8"}>
                    {singlePost.tags.map((tag) =>
                      isPreview ? (
                        <span
                          key={tag}
                          className="px-3 py-1 bg-gray-100 dark:bg-neutral-900 rounded-full text-xs border border-gray-200 dark:border-neutral-800"
                        >
                          {tag}
                        </span>
                      ) : (
                        <Link
                          key={tag}
                          to={`/blog?tag=${encodeURIComponent(tag)}`}
                          className="px-3 py-1 bg-gray-100 dark:bg-neutral-900 text-sm rounded-full border border-gray-200 dark:border-neutral-800 hover:bg-gray-200 dark:hover:bg-neutral-800 transition-colors"
                        >
                          {tag}
                        </Link>
                      ),
                    )}
                  </div>
                </div>
              )}
            </article>
          );
        }}
      </DataLoader>

      <Modal
        isOpen={!!lightboxImage}
        onClose={() => setLightboxImage(null)}
        variant="lightbox"
      >
        {lightboxImage && (
          <img
            src={lightboxImage}
            alt="Expanded blog image"
            className="max-w-full max-h-[90vh] object-contain cursor-zoom-out"
            onClick={() => setLightboxImage(null)}
          />
        )}
      </Modal>
    </div>
  );
};
