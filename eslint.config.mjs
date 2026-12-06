import globals from "globals";
import js from "@eslint/js";

export default [{
    ignores: ["docs/**/*.js", ".venv/**/*.js"],
}, js.configs.recommended, {
    languageOptions: {
        globals: {
            ...globals.node,
        },

        ecmaVersion: "latest",
        sourceType: "commonjs",
    },

    rules: {
        indent: ["error", 4],
        "linebreak-style": ["error", "unix"],
        quotes: ["error", "single"],
        semi: ["error", "always"],
        "no-console": "off",

        "no-unused-vars": ["error", {
            args: "none",
        }],

        complexity: ["error", 5],
        "max-lines-per-function": ["error", 35],

        "max-len": ["error", {
            code: 120,
            ignoreUrls: true,
        }],

        eqeqeq: ["error", "always"],
        curly: "error",
    },
}, {
    files: ["test/*.js"],

    rules: {
        "no-unused-vars": "off",
        "max-len": "off",
        "max-lines-per-function": "off",
    },
}];
