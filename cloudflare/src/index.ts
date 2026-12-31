// Serves /api/contact. Every other path is a static file and never gets here.

const LIMITS = { name: 100, email: 254, minMessage: 10, message: 5000, body: 32_768 };
const EMAIL_PATTERN = /^[^@\s<>()[\],;:\\"]+@[^@\s<>()[\],;:\\"]+\.[A-Za-z0-9-]{2,}$/;

const reply = (status: number, error?: string) =>
	Response.json(error ? { error } : { ok: true }, {
		status,
		headers: { "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff" },
	});

export default {
	async fetch(request, env): Promise<Response> {
		const url = new URL(request.url);
		if (url.pathname !== "/api/contact") return reply(404, "Not found.");
		if (request.method !== "POST") return reply(405, "Method not allowed.");
		// Only accept the form on this site, not posts from other websites.
		if (request.headers.get("Origin") !== url.origin) return reply(403, "Forbidden.");
		if (!(Number(request.headers.get("Content-Length")) <= LIMITS.body)) {
			return reply(413, "Your message is too long! Please shorten it.");
		}

		let form: FormData;
		try {
			form = await request.formData();
		} catch {
			return reply(400, "Please fill in the form and try again.");
		}
		const field = (key: string) => {
			const value = form.get(key);
			return typeof value === "string" ? value.trim() : "";
		};

		// Hidden field: people never see it, but bots tend to fill it in.
		if (field("website")) return reply(200);

		// Collapse whitespace so a name can't add extra email headers.
		const name = field("name").replace(/\s+/g, " ");
		const email = field("email");
		const message = field("message");
		if (!name || !email || !message) return reply(400, "All fields are required!");
		if (name.length > LIMITS.name || email.length > LIMITS.email || message.length > LIMITS.message) {
			return reply(400, "Your message is too long! Please shorten it.");
		}
		if (!EMAIL_PATTERN.test(email)) return reply(400, "Please enter a valid email address!");
		if (message.length < LIMITS.minMessage) {
			return reply(400, "Your message is too short! Please provide more details.");
		}

		const visitor = request.headers.get("CF-Connecting-IP") ?? "unknown";
		if (!(await env.VISITOR_LIMIT.limit({ key: visitor })).success) {
			return reply(429, "Please wait a minute before sending another message.");
		}
		if (!(await env.SITE_LIMIT.limit({ key: "contact" })).success) {
			return reply(429, "Too many messages right now. Please try again later.");
		}

		try {
			await env.EMAIL.send({
				from: { email: env.CONTACT_FROM, name: "Portfolio contact form" },
				to: env.CONTACT_TO,
				replyTo: email,
				subject: `New Contact Form Submission from ${name}`,
				// Plain text, so visitors can't put links or markup into the email.
				text: `Name: ${name}\nEmail: ${email}\n\n${message}\n`,
			});
		} catch (error) {
			// Details go to the Worker logs, not to the visitor.
			console.error("Contact form: sending failed", error);
			return reply(502, "Sorry, your message couldn't be sent. Please try again later.");
		}
		return reply(200);
	},
} satisfies ExportedHandler<Env>;
