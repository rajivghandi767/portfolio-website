import { useEffect } from "react";
import { useParams } from "react-router-dom";
import { BlogPost as BlogPostType } from "../../types";
import apiService from "../../services/api";
import useApi from "../../hooks/useApi";
import { BlogPostArticle } from "../common/BlogPostArticle";

const BlogPost = () => {
  const { slug } = useParams<{ slug: string }>();

  const {
    data: post,
    isLoading,
    error,
  } = useApi<BlogPostType>(() => apiService.blog.getOne(slug ?? ""), [slug]);

  useEffect(() => {
    window.scrollTo(0, 0);
  }, [slug]);

  return (
    <BlogPostArticle
      post={post}
      isLoading={isLoading}
      error={error}
      emptyMessage="This blog post could not be found."
    />
  );
};

export default BlogPost;
