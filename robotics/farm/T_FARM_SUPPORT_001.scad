// T-FARM-001 tomato structural support reference.
// Design-status: PARAMETRIC_DRAFT_NOT_LOAD_RATED.
// Intended for CAD export and guarded prototype review only.

// Dimensions are millimeters.
height = 600;
post_outer_d = 42;
post_inner_d = 18;
base_width = 50;
base_depth = 50;
base_thickness = 10;
corner_radius = 6;
tie_slot_width = 7;
tie_slot_height = 16;
tie_slot_z = 120;
tie_slot_interval = 600;
base_drain_d = 6;
quality = 72;

assert(height >= 150 && height <= 1800, "height exceeds reference bounds");
assert(post_outer_d >= 30 && post_inner_d > 0, "invalid post diameters");
assert(post_inner_d + 10 < post_outer_d, "wall thickness is insufficient");
assert(base_width >= 30 && base_depth >= 30, "base dimensions are invalid");
assert(base_thickness >= 8 && base_thickness <= 25, "base thickness is invalid");
assert(tie_slot_width >= 4 && tie_slot_width <= 15, "tie slot width is invalid");
assert(tie_slot_height >= 8 && tie_slot_height <= 30, "tie slot height is invalid");

module rounded_base() {
    linear_extrude(height = base_thickness)
        offset(r = corner_radius)
            square(
                [base_width - 2 * corner_radius,
                 base_depth - 2 * corner_radius],
                center = true
            );
}

module post() {
    difference() {
        cylinder(h = height - base_thickness, d = post_outer_d, $fn = quality);
        translate([0, 0, base_thickness])
            cylinder(
                h = height - 2 * base_thickness + 1,
                d = post_inner_d,
                $fn = quality
            );
    }
}

module tie_slot(z) {
    translate([0, -post_outer_d / 2 - 1, z])
        cube(
            [tie_slot_width, post_outer_d + 2, tie_slot_height],
            center = true
        );
}

module drainage_path() {
    for (x = [-base_width / 4, base_width / 4])
        for (y = [-base_depth / 4, base_depth / 4])
            translate([x, y, -1])
                cylinder(h = base_thickness + 2, d = base_drain_d, $fn = 36);
}

module tomato_support_reference() {
    difference() {
        union() {
            rounded_base();
            translate([0, 0, base_thickness])
                post();
        }

        drainage_path();
        for (z = [base_thickness + tie_slot_z :
                  tie_slot_interval :
                  height - base_thickness - tie_slot_height])
            tie_slot(z);
    }
}

tomato_support_reference();
