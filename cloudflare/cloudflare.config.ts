import { bindings, defineConfig, triggers } from "cf/config";
import * as entrypoint from "./src/index.ts" with { type: "cf-worker" };

export default defineConfig({
	worker: {
		name: "py-portfolio",
		compatibilityDate: "2026-12-30",
		entrypoint,
		workersDev: true,
		triggers: [triggers.fetch({ pattern: "lewismcdonald.site/*", zone: "lewismcdonald.site" })],
		assets: { notFoundHandling: "404-page" },
		observability: { enabled: true },
		env: {
			EMAIL: bindings.sendEmail({}),
			CONTACT_FROM: bindings.text("contact@lewismcdonald.site"),
			// The address that receives messages. Set as a secret, as this repo is public.
			CONTACT_TO: bindings.secret(),
			// Counted per Cloudflare location, as the free plan has no global count.
			VISITOR_LIMIT: bindings.rateLimit({ namespace: "1001", simple: { limit: 2, period: 60 } }),
			SITE_LIMIT: bindings.rateLimit({ namespace: "1002", simple: { limit: 10, period: 60 } }),
		},
	},
});
