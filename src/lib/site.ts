import { createReader } from "@keystatic/core/reader";
import keystaticConfig from "../../keystatic.config";

export const reader = createReader(process.cwd(), keystaticConfig);

export async function getSiteSettings() {
  const saved = await reader.singletons.siteSettings.read();

  return {
    brandName: saved?.brandName || "Bakerlooms",
    shortDescription:
      saved?.shortDescription ||
      "Bakerlooms CTC tea. Strong, full-bodied chai for every home.",
    email: saved?.email || "",
    phone: saved?.phone || "",
    whatsapp: saved?.whatsapp || "",
    addressLines: saved?.addressLines || "",
    fssaiNumber: saved?.fssaiNumber || "",
    instagramUrl: saved?.instagramUrl || "",
    facebookUrl: saved?.facebookUrl || "",
  };
}