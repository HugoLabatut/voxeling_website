/**
-> Gestionara - colors.ts
-> Color luminance and contrast
-> Copyright (c) Voxeling. All rights reserved.
**/

// Same WCAG formulas as the server (voxeling_main/models.py)

function luminance(color: string): number {
    const channels = [1, 3, 5].map((index) => {
        const value = parseInt(color.slice(index, index + 2), 16) / 255;
        return value <= 0.03928 ? value / 12.92 : ((value + 0.055) / 1.055) ** 2.4;
    });
    return 0.2126 * channels[0] + 0.7152 * channels[1] + 0.0722 * channels[2];
}

export function readableTextOn(color: string): string {
    return luminance(color) > 0.179 ? '#000000' : '#ffffff';
}

export function contrastRatio(first: string, second: string): number {
    const [light, dark] = [luminance(first), luminance(second)].sort((a, b) => b - a);
    return (light + 0.05) / (dark + 0.05);
}
