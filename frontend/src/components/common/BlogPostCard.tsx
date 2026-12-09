import { Link } from "react-router-dom";
import { MAX_CARD_TAGS } from "../../constants";
import { BlogPost } from "../../types";
import { Calendar } from "./Icons";
import { SafeHtml } from "./SafeHtml";
import { formatPostDate } from "../../utils/dateUtils";
import imageUtils from "../../utils/imageUtils";

interface BlogPostCardProps {
  post: BlogPost;
  isEager?: boolean;
}

export const BlogPostCard = ({ post, isEager = false }: BlogPostCardProps) => {
  const formattedDate = formatPostDate(
    post.publish_date || post.created_on,
    "short",
  );

  return (
    <div className="bg-bg-light dark:bg-bg-dark text-brand-light dark:text-brand-dark border-2 border-gray-200 dark:border-neutral-800 rounded-lg overflow-hidden shadow-sm transition-all duration-200 hover:shadow-md hover:scale-[1.02] md:flex group">
      <div className="bg-transparent flex items-center justify-center w-full md:w-1/3 md:aspect-[4/3] flex-shrink-0 overflow-hidden relative">
        <img
          src={imageUtils.getImageUrl(post.image_url, "blogPost")}
          alt={post.title}
          width={post.image_width}
          height={post.image_height}
          loading={isEager ? "eager" : "lazy"}
          decoding={isEager ? "sync" : "async"}
          className="w-full h-auto md:absolute md:inset-0 md:h-full md:object-cover transition-transform duration-500 group-hover:scale-105"
        />
      </div>

      <div className="p-6 md:w-2/3 flex flex-col justify-center">
        {formattedDate && (
          <div className="flex items-center gap-2 text-xs mb-2 text-gray-500 dark:text-gray-400">
            <Calendar size={12} />
            <time dateTime={formattedDate.iso}>{formattedDate.display}</time>
          </div>
        )}

        <Link to={`/blog/${post.slug || post.id}`}>
          <h2 className="text-2xl font-semibold mb-3 hover:text-neutral-500 dark:hover:text-neutral-400 transition-colors">
            {post.title}
          </h2>
        </Link>

        {post.tags && post.tags.length > 0 && (
          <div className="flex flex-wrap gap-2 mb-4">
            {post.tags.slice(0, MAX_CARD_TAGS).map((tag) => (
              <Link
                key={`${post.id}-${tag}`}
                to={`/blog?tag=${encodeURIComponent(tag)}`}
                className="px-2 py-1 bg-gray-100 dark:bg-neutral-900 text-xs rounded-full border border-gray-200 dark:border-neutral-800 hover:bg-gray-200 dark:hover:bg-neutral-800 transition-colors z-10 relative"
                onClick={(e) => e.stopPropagation()}
              >
                {tag}
              </Link>
            ))}
          </div>
        )}

        <SafeHtml
          className="text-gray-600 dark:text-gray-400 line-clamp-4 prose prose-sm dark:prose-invert max-w-none"
          html={post.body}
        />
      </div>
    </div>
  );
};
