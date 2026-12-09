import { useEffect } from "react";
import { useParams, useSearchParams } from "react-router-dom";
import { BlogPost as BlogPostType } from "../../types";
import apiService from "../../services/api";
import useApi from "../../hooks/useApi";
import { BlogPostArticle } from "../common/BlogPostArticle";

const BlogPreview = () => {
  const { slug } = useParams<{ slug: string }>();
  const [searchParams] = useSearchParams();
  const token = searchParams.get("token");

  const {
    data: post,
    isLoading,
    error,
  } = useApi<BlogPostType>(
    () => apiService.blog.getPreview(slug ?? "", token),
    [slug, token],
  );

  useEffect(() => {
    window.scrollTo(0, 0);
  }, [slug]);

  return (
    <BlogPostArticle
      post={post}
      isLoading={isLoading}
      error={error}
      emptyMessage="This draft post could not be found or you are not authorized to view it."
      isPreview
    />
  );
};

export default BlogPreview;
