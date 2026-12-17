/**
-> Gestionara - moduleRuntime.ts
-> Loads prebuilt module front ends in the browser
-> Copyright (c) Voxeling. All rights reserved.
**/

import * as React from 'react';
import * as jsxRuntime from 'react/jsx-runtime';
import * as router from 'react-router-dom';
import * as sdk from '../sdk';

// Built by scripts/build-module.mjs, which refers to these globals by name
declare global {
    interface Window {
        GestionaraShared?: Record<string, unknown>;
        GestionaraModules?: Record<string, sdk.GestionaraModule | undefined>;
    }
}

window.GestionaraShared = { react: React, jsxRuntime, router, sdk };

export type ModuleFrontAssets = {
    js: string;
    css: string | null;
}

function loadStylesheet(href: string) {
    const link = document.createElement('link');
    link.rel = 'stylesheet';
    link.href = href;
    document.head.append(link);
}

export function loadModuleFront(name: string, assets: ModuleFrontAssets): Promise<sdk.GestionaraModule> {
    return new Promise((resolve, reject) => {
        const script = document.createElement('script');
        script.src = assets.js;
        script.onload = () => {
            const front = window.GestionaraModules?.[name];
            if (front?.name !== name) {
                reject(new Error(`Module ${name}: no front end named "${name}" in ${assets.js}`));
                return;
            }
            if (assets.css) {
                loadStylesheet(assets.css);
            }
            resolve(front);
        };
        script.onerror = () => {
            script.remove();
            reject(new Error(`Module ${name}: unable to load ${assets.js}`));
        };
        document.head.append(script);
    });
}
