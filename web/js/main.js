/* RequireJS entry point: loaded by index.html through data-main, so baseUrl is web/js and module ids are app/<name>. */
require.config({
    paths: {}
});

require(['app/ui'], function (ui) {
    ui.start();
});
