/* r.js optimizer configuration (RequireJS 2.1.22). Run: node node_modules/requirejs/bin/r.js -o build.js   UNVERIFIED: never run.
 * The application also runs WITHOUT this step: index.html loads the AMD modules directly with require.js. */
({
    baseUrl: 'web/js',
    mainConfigFile: 'web/js/main.js',
    name: 'main',
    out: 'web/dist/main.min.js',
    optimize: 'uglify2',
    generateSourceMaps: false,
    preserveLicenseComments: true
})
