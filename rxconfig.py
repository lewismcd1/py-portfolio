import reflex as rx

config = rx.Config(
    app_name="py_portfolio",
    deploy_url="https://lewismcdonald.site",  # used in the sitemap
    show_built_with_reflex=False,
    plugins=[rx.plugins.RadixThemesPlugin(), rx.plugins.SitemapPlugin()],
)
