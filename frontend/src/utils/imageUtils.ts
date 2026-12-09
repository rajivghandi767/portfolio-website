const PLACEHOLDERS = {
  profile: { width: 200, height: 200, text: "Profile" },
  project: { width: 400, height: 250, text: "Project" },
  blogPost: { width: 800, height: 400, text: "Blog Image" },
  card: { width: 300, height: 190, text: "Card" },
  default: { width: 400, height: 300, text: "Image" },
} as const;

export type PlaceholderType = keyof typeof PLACEHOLDERS;

function createPlaceholderDataUrl(type: PlaceholderType = "default"): string {
  const config = PLACEHOLDERS[type];

  const svg = `
      <svg xmlns="http://www.w3.org/2000/svg" width="${config.width}" height="${config.height}" viewBox="0 0 ${config.width} ${config.height}">
        <rect width="100%" height="100%" fill="#171717"/>
        <text x="50%" y="50%" font-family="ui-monospace, monospace" font-size="16" text-anchor="middle" dominant-baseline="middle" fill="#525252">
          ${config.text}
        </text>
      </svg>
    `;

  return `data:image/svg+xml;base64,${btoa(svg.trim())}`;
}

const imageUtils = {
  getImageUrl: (imagePath: unknown, type: PlaceholderType = "default"): string => {
    if (typeof imagePath !== "string" || !imagePath) {
      return createPlaceholderDataUrl(type);
    }

    if (imagePath.startsWith("http") || imagePath.startsWith("data:")) {
      return imagePath;
    }

    const baseUrl = (import.meta.env?.VITE_API_URL as string | undefined) || "";
    return `${baseUrl.replace(/\/$/, "")}${imagePath.startsWith("/") ? "" : "/"}${imagePath}`;
  },
};

export default imageUtils;
