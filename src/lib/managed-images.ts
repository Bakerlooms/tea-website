import type { ImageMetadata } from "astro";

const managedImages = import.meta.glob<{ default: ImageMetadata }>(
  "/src/assets/managed/**/*.{jpg,jpeg,png,webp,avif,JPG,JPEG,PNG,WEBP,AVIF}",
  { eager: true }
);

export function resolveManagedImage(
  path?: string | null
): ImageMetadata | undefined {
  if (!path) return undefined;
  const filename = path.split("/").pop()?.toLowerCase();
  if (!filename) return undefined;
  const match = Object.entries(managedImages).find(([key]) =>
    key.toLowerCase().endsWith("/" + filename)
  );
  return match?.[1]?.default;
}