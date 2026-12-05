import { createReader } from "@keystatic/core/reader";
import keystaticConfig from "../../keystatic.config";
import { settings, businessAddress } from "./settings";

export const reader = createReader(process.cwd(), keystaticConfig);

export async function getSiteSettings() {
  const saved = await reader.singletons.siteSettings.read();

  return {
    brandName: settings.tradeName || settings.siteName,
    shortDescription:
      saved?.shortDescription ||
      "Bakerlooms CTC tea. Strong, full-bodied chai for every home.",
    email: settings.email,
    phone: settings.phone,
    whatsapp: settings.whatsapp,
    addressLines: businessAddress(),
    fssaiNumber: settings.fssaiNumber,
    instagramUrl: saved?.instagramUrl || "",
    facebookUrl: saved?.facebookUrl || "",
  };
}
