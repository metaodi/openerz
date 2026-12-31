'use strict';

/*
 * Symbols and colors of the waste types for the PDF calendar.
 *
 * Every icon is drawn on a 24x24 grid and consists of a list of shapes:
 * - `fill`: SVG path filled with the color of the waste type
 * - `cut`: SVG path filled white (to "cut out" details of a shape)
 * - `stroke`: SVG path stroked with the color of the waste type
 * The colors are the same as on the website (docs/assets/css/app.css).
 */

var CIRCLE = function(cx, cy, r) {
    return 'M' + (cx - r) + ' ' + cy +
        'a' + r + ' ' + r + ' 0 1 0 ' + (2 * r) + ' 0' +
        'a' + r + ' ' + r + ' 0 1 0 ' + (-2 * r) + ' 0z';
};

/* eslint-disable max-len */
var ICONS = {
    // garbage bag with a knot
    waste: {
        color: '#475569',
        shapes: [
            { fill: 'M8 2.5c1.3.8 2.6 1.2 4 1.2s2.7-.4 4-1.2l-1.6 3.6C18 7.6 20.5 11.6 20.5 16c0 3.4-1.2 5.5-2.6 5.5H6.1c-1.4 0-2.6-2.1-2.6-5.5 0-4.4 2.5-8.4 6.1-9.9z' },
            { cut: 'M9.6 7.2h4.8l-.4 1H10z' }
        ]
    },
    // leaf
    organic: {
        color: '#16a34a',
        shapes: [
            { fill: 'M12 1.5C7.2 5.3 4.8 9.6 4.8 13.6c0 3.7 2.8 6.6 6.2 7.1V23h2v-2.3c3.4-.5 6.2-3.4 6.2-7.1 0-4-2.4-8.3-7.2-12.1z' },
            { cut: 'M11.4 9h1.2v9.6h-1.2z' }
        ]
    },
    // stack of newspapers
    paper: {
        color: '#2563eb',
        shapes: [
            { fill: 'M12 2.5l10 5-10 5-10-5z' },
            { fill: 'M2 11.5l2.2-1.1 7.8 3.9 7.8-3.9 2.2 1.1-10 5z' },
            { fill: 'M2 15.5l2.2-1.1 7.8 3.9 7.8-3.9 2.2 1.1-10 5z' }
        ]
    },
    // plastic bottle
    plastic: {
        color: '#ca8a04',
        shapes: [
            { fill: 'M10 1.5h4v2.2c0 .7.3 1.1.8 1.6C16.5 6.8 18 8.6 18 11.3V21c0 .8-.7 1.5-1.5 1.5h-9C6.7 22.5 6 21.8 6 21v-9.7c0-2.7 1.5-4.5 3.2-6 .5-.5.8-.9.8-1.6z' },
            { cut: 'M8.2 12.2h7.6v5H8.2z' }
        ]
    },
    // cardboard box
    cardboard: {
        color: '#b45309',
        shapes: [
            { fill: 'M12 2.5l9.5 4.2v10.6L12 21.5l-9.5-4.2V6.7z' },
            { cut: 'M3.6 7.6l.6-1.2 7.8 3.5 7.8-3.5.6 1.2-7.8 3.5v9.4h-1.2v-9.4z' },
            { cut: 'M6.6 5.2l1.4-.6 8.2 3.6-1.4.6z' }
        ]
    },
    // hexagon nut
    metal: {
        color: '#0891b2',
        shapes: [
            { fill: 'M7 3h10l5.2 9-5.2 9H7l-5.2-9z' },
            { cut: CIRCLE(12, 12, 4) }
        ]
    },
    // glass bottle
    glass: {
        color: '#0d9488',
        shapes: [
            { fill: 'M10 1.5h4v6.3c0 1 .5 1.6 1.2 2.3 1 1 1.8 2 1.8 3.9v7c0 .8-.7 1.5-1.5 1.5h-7c-.8 0-1.5-.7-1.5-1.5v-7c0-1.9.8-2.9 1.8-3.9.7-.7 1.2-1.3 1.2-2.3z' },
            { cut: 'M10 4.2h4v1h-4z' },
            { cut: 'M8.6 14.5h6.8v4.5H8.6z' }
        ]
    },
    // hazardous waste: flask
    special: {
        color: '#dc2626',
        shapes: [
            { fill: 'M8.5 2h7v2h-1.2v5.2l5.9 9.7c.9 1.5-.2 3.1-1.8 3.1H5.6c-1.6 0-2.7-1.6-1.8-3.1l5.9-9.7V4H8.5z' },
            { cut: 'M8.7 14h6.6l-1.3-2.2h-4z' }
        ]
    },
    // t-shirt
    textile: {
        color: '#db2777',
        shapes: [
            { fill: 'M8.3 2.5c.4 1.8 1.8 2.8 3.7 2.8s3.3-1 3.7-2.8l6.3 3-2.3 5.2-2.7-1.1V21.5H7V9.6l-2.7 1.1L2 5.5z' }
        ]
    },
    // mobile recycling: truck
    mobile: {
        color: '#7c3aed',
        shapes: [
            { fill: 'M1.5 5h12.5v11.5H1.5z' },
            { fill: 'M15 8.5h4.2l3.3 4.2v3.8H15z' },
            { fill: CIRCLE(6, 18.5, 2.4) },
            { fill: CIRCLE(18, 18.5, 2.4) },
            { cut: CIRCLE(6, 18.5, 1) },
            { cut: CIRCLE(18, 18.5, 1) },
            { cut: 'M16.4 9.9h2.2l2 2.6h-4.2z' }
        ]
    },
    // chipping service: tree
    chipping_service: {
        color: '#65a30d',
        shapes: [
            { fill: 'M12 1.5c3.3 0 6 2.6 6 5.9v.2c1.8.9 3 2.7 3 4.8 0 3-2.4 5.4-5.4 5.4H13v4.7h-2v-4.7H8.4C5.4 17.8 3 15.4 3 12.4c0-2.1 1.2-3.9 3-4.8v-.2c0-3.3 2.7-5.9 6-5.9z' }
        ]
    },
    // bulky goods: armchair
    bulky_goods: {
        color: '#ea580c',
        shapes: [
            { fill: 'M6.5 3.5h11c1.4 0 2.5 1.1 2.5 2.5v2.6c-.6-.2-1.2-.3-1.8-.1-1.4.4-2.2 1.7-2.2 3.1v1.4H8v-1.4c0-1.4-.8-2.7-2.2-3.1-.6-.2-1.2-.1-1.8.1V6c0-1.4 1.1-2.5 2.5-2.5z' },
            { fill: 'M4.5 9.8c1.1 0 2 .9 2 2v2.9h11v-2.9c0-1.1.9-2 2-2s2 .9 2 2v6.7h-2v2h-2v-2H6.5v2h-2v-2h-2v-6.7c0-1.1.9-2 2-2z' }
        ]
    },
    // incombustibles: bucket
    incombustibles: {
        color: '#78716c',
        shapes: [
            { stroke: 'M5.5 8C5.5 3 18.5 3 18.5 8' },
            { fill: 'M3.5 7.5h17l-2.1 14H5.6z' },
            { cut: 'M5 10h14l-.2 1.2H5.2z' }
        ]
    },
    // Ökibus: bus
    oekibus: {
        color: '#4f46e5',
        shapes: [
            { fill: 'M5.5 2.5h13c1.4 0 2.5 1.1 2.5 2.5v13.5h-1.5v2.5c0 .6-.4 1-1 1h-1.5c-.6 0-1-.4-1-1v-2.5h-8v2.5c0 .6-.4 1-1 1H5.5c-.6 0-1-.4-1-1v-2.5H3V5c0-1.4 1.1-2.5 2.5-2.5z' },
            { cut: 'M5 6h14v6H5z' },
            { cut: CIRCLE(7, 15.5, 1.2) },
            { cut: CIRCLE(17, 15.5, 1.2) }
        ]
    }
};

// tram (Zurich: eTram and Cargotram, collections at tram stops)
var TRAM = [
    { fill: 'M7 1.5h10v2h-4v2h3.5c1.4 0 2.5 1.1 2.5 2.5v10c0 1.1-.9 2-2 2l1.5 2.5h-2.2L14.8 20H9.2l-1.5 2.5H5.5L7 20c-1.1 0-2-.9-2-2V8c0-1.4 1.1-2.5 2.5-2.5H11v-2H7z' },
    { cut: 'M7 8.5h10v5H7z' },
    { cut: CIRCLE(8.5, 16.5, 1.1) },
    { cut: CIRCLE(15.5, 16.5, 1.1) }
];
ICONS.etram = { color: '#0f766e', shapes: TRAM };
ICONS.cargotram = { color: '#a16207', shapes: TRAM };
/* eslint-enable max-len */

var FALLBACK = {
    color: '#64748b',
    shapes: [ { fill: CIRCLE(12, 12, 8) } ]
};

exports.icon = icon;
exports.color = color;
exports.drawIcon = drawIcon;
exports.drawBadge = drawBadge;
exports.TYPE_ORDER = Object.keys(ICONS);

function icon(type) {
    return ICONS[type] || FALLBACK;
}

function color(type) {
    return icon(type).color;
}

function drawShape(doc, shape, colors) {
    if (shape.fill) {
        doc.path(shape.fill).fill(colors.fill);
    } else if (shape.cut) {
        doc.path(shape.cut).fill(colors.cut);
    } else if (shape.stroke) {
        doc.lineWidth(2).lineCap('round').path(shape.stroke).stroke(colors.fill);
    }
}

// draw the icon of `type` with its top left corner at (x, y) and the given size
function drawIcon(doc, type, x, y, size, colors) {
    var info = icon(type);
    doc.save();
    doc.translate(x, y).scale(size / 24);
    info.shapes.forEach(function(shape) {
        drawShape(doc, shape, colors || { fill: info.color, cut: '#ffffff' });
    });
    doc.restore();
}

// draw the icon as white symbol on a colored circle (center cx/cy, diameter `size`)
function drawBadge(doc, type, cx, cy, size) {
    var info = icon(type);
    var inner = size * 0.66;
    doc.circle(cx, cy, size / 2).fill(info.color);
    drawIcon(doc, type, cx - inner / 2, cy - inner / 2, inner, { fill: '#ffffff', cut: info.color });
}
