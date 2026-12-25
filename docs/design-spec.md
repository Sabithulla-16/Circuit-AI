PROJECT: PROMPT-TO-CIRCUIT AI
TASK: COMPLETE WEBSITE REDESIGN AND UNIFIED APPLICATION DESIGN

Redesign the existing Prompt-to-Circuit AI website into a complete, premium, responsive electronics engineering web application.

IMPORTANT:
This is a WEB APPLICATION, not a Flutter or native mobile application.

Design it as a professional desktop-first web platform with responsive tablet and mobile layouts.

The existing Stitch project contains previously designed screens. Use those screens as the foundation, but unify, refine, and redesign the complete experience so that all pages look and behave like one coherent product.

Do not create 18 disconnected website pages.

Create one consistent engineering application with:
- Shared global navigation.
- Shared project workspace navigation.
- Reusable components.
- Consistent page layouts.
- Consistent interaction patterns.
- Responsive behavior.
- A unified design system.

==================================================
1. PRODUCT VISION
==================================================

Product Name: Prompt-to-Circuit AI

Product Category: AI-Powered Electronics Engineering Platform.

Core Concept:

Users describe an electronics project using natural language.

The application transforms that description into an engineering project through a structured pipeline:

1. Understand project requirements.
2. Select compatible hardware components.
3. Design circuit architecture.
4. Generate electronic schematics.
5. Generate physical wiring diagrams.
6. Generate Arduino firmware.
7. Validate electrical connections.
8. Compile firmware.
9. Simulate supported electrical behavior.
10. Generate assembly instructions.
11. Export engineering artifacts.

This is not a generic AI chatbot.

It is an engineering application that combines AI reasoning with deterministic hardware engineering tools.

The interface should communicate precision, reliability, technical capability, and usability.

==================================================
2. DESIGN DIRECTION — ARCTIC WHITE
==================================================

Use a clean, premium, light-first engineering design system.

The application should feel like a combination of:
- Modern developer tools.
- Professional electronics engineering software.
- A clean SaaS dashboard.
- A lightweight EDA workspace.

COLOR TOKENS:

Background: #F7F9FC
Surface: #FFFFFF
Secondary Surface: #EFF3F8

Primary: #3867F5
Secondary: #13B8CE

Success: #169B70
Warning: #D99224
Error: #DC525F

Primary Text: #182235
Secondary Text: #68768A
Border: #E1E7EF

COLOR USAGE:

Blue:
Primary actions, active navigation, selected states, important controls.

Cyan:
AI-related actions, intelligent assistance, contextual suggestions.

Green:
Successful validation, completed generation stages, successful compilation.

Amber:
Warnings, incomplete configuration, manual verification required.

Red:
Errors, failed operations, critical validation problems.

White:
Cards, panels, editors, toolbars, and content surfaces.

Avoid:
- Excessive gradients.
- Purple AI gradients.
- Glassmorphism.
- Excessive shadows.
- Decorative animations.
- Oversized rounded cards.
- Unnecessary floating elements.
- Excessive chips and badges.
- Generic AI-generated dashboard aesthetics.

==================================================
3. TYPOGRAPHY AND VISUAL LANGUAGE
==================================================

Use a modern professional sans-serif font.

Recommended:
Inter.

Typography hierarchy:

Page Titles:
26–32px, semibold.

Section Titles:
18–22px, semibold.

Card Titles:
15–17px, semibold.

Body:
14–15px.

Secondary Text:
12–13px.

Technical Labels:
12–13px.

Code:
JetBrains Mono or another professional monospace font.

Maintain:
- Consistent spacing.
- Strong information hierarchy.
- Comfortable readability.
- Clear alignment.
- Restrained use of color.
- Consistent icon sizes.

Use Lucide-style icons.

Avoid mixing unrelated icon styles.

==================================================
4. APPLICATION STRUCTURE
==================================================

The application contains two navigation systems.

A. GLOBAL APPLICATION NAVIGATION

Used outside individual projects.

Sidebar:

- Dashboard
- My Projects
- Hardware Catalogue
- Templates
- Settings

Place the application logo at the top.

Place user profile and account information at the bottom.

B. PROJECT WORKSPACE NAVIGATION

Used inside an individual project.

Sidebar:

PROJECT

- Overview
- Requirements
- Architecture

DESIGN

- Circuit Designer
- Wiring Diagram
- Components & BOM

ENGINEERING

- Validation
- Firmware
- Compilation
- Simulation

DOCUMENTATION

- Assembly Guide
- Version History
- Export Center

The active page should have:
- Blue icon.
- Blue text.
- Subtle blue background.
- Clear active-state indicator.

The project name and board type should appear near the top of the workspace navigation.

==================================================
5. GLOBAL APPLICATION LAYOUT
==================================================

Desktop Layout:

Use a persistent left sidebar approximately 240–260px wide.

Main content occupies the remaining viewport.

Use a consistent top header containing:
- Breadcrumb navigation.
- Page title or contextual information.
- Search where relevant.
- Notifications.
- User avatar.

Use a consistent content container.

Avoid excessively wide content on pages with forms or documentation.

Use a maximum readable content width where appropriate.

Engineering workspaces such as Circuit Designer and Simulation should use available viewport width.

The application must feel like one integrated desktop engineering environment.

==================================================
6. SCREEN 01 — DASHBOARD
==================================================

Purpose:
Main application entry point and project management overview.

Layout:

GLOBAL SIDEBAR:
- Dashboard
- My Projects
- Hardware Catalogue
- Templates
- Settings

HEADER:
- Dashboard breadcrumb.
- Search.
- Notifications.
- Theme control.
- User avatar.

WELCOME SECTION:

Title:
"Build your next hardware project."

Subtitle:
"Transform your ideas into validated circuits, firmware and simulation-ready engineering projects."

Primary action:
+ Create New Project

Secondary action:
Explore Templates

AI QUICK CREATE:

Create a prominent prompt composer.

Placeholder:
"Describe the electronics project you want to build..."

Include:
- Board selection.
- AI icon.
- Generate Project button.
- Example prompts.

PROJECT STATISTICS:

Four compact metric cards:
- Total Projects.
- Completed.
- In Progress.
- Needs Attention.

RECENT PROJECTS:

Display a structured project table.

Columns:
- Project Name.
- Hardware Board.
- Last Modified.
- Generation Status.
- Validation Status.
- Action.

Example projects:
- Smart Irrigation System.
- Automated Streetlight.
- Climate Monitoring Station.
- Ultrasonic Parking Assistant.

STARTER TEMPLATES:

Show eight compact template cards:
- Smart Streetlight.
- Smart Irrigation.
- Climate Monitor.
- Parking Sensor.
- IR Obstacle Gate.
- Bluetooth Relay Controller.
- Dual-Motor Robot Driver.
- Wi-Fi Greenhouse Sensor Node.

==================================================
7. SCREEN 02 — CREATE PROJECT
==================================================

Purpose:
Collect project requirements before AI generation.

HEADER:

Title:
Create New Project

PROJECT DETAILS:

Fields:
- Project Name.
- Project Description.
- Project Category.

Categories:
- IoT.
- Robotics.
- Home Automation.
- Sensor Systems.
- Industrial Automation.
- Other.

IDEA DESCRIPTION:

Large text area.

Placeholder:
"Describe how your electronics project should work. Mention sensors, outputs, automation logic, and expected behavior..."

Show example prompt suggestions.

HARDWARE CONFIGURATION:

Board selection cards:

- Arduino Uno R3.
- Arduino Nano Classic.
- Arduino Mega 2560.
- Arduino Leonardo.

Each card displays:
- Board illustration.
- Board name.
- Pin information.
- Selection indicator.

Additional options:
- Component Selection: Automatic / Manual.
- Power Supply: Automatic / USB / External.
- Additional Constraints.

GENERATION OPTIONS:

Selectable options:
- Circuit Schematic.
- Wiring Diagram.
- Firmware Code.
- Electrical Validation.
- Circuit Simulation.
- Bill of Materials.
- Assembly Guide.

All enabled by default.

BOTTOM ACTIONS:

- Save as Draft.
- Generate Circuit.

==================================================
8. SCREEN 03 — GENERATION PROGRESS
==================================================

Purpose:
Display the real engineering pipeline.

HEADER:

Title:
Building your circuit...

Project:
Smart Irrigation System.

Board:
Arduino Uno R3.

OVERALL PROGRESS:

Display:
- Percentage.
- Progress bar.
- Current stage.
- Estimated remaining time.

ENGINEERING PIPELINE:

Use a vertical connected timeline.

Stages:

01. Requirement Analysis.
02. Component Selection.
03. Circuit Architecture.
04. Schematic Generation.
05. Firmware Generation.
06. Electrical Validation.
07. Firmware Compilation.
08. Circuit Simulation.

Each stage has:
- Icon.
- Number.
- Description.
- Status.
- Progress indicator.

Statuses:
- Completed.
- In Progress.
- Waiting.
- Failed.

LIVE ACTIVITY:

Show a readable terminal-inspired activity feed.

Example:

Project request received.
Analysing project requirements...
Arduino Uno R3 selected.
Identifying compatible sensors...
Component compatibility checked.
Planning circuit architecture...

GENERATED ARTIFACTS:

- Requirements Specification.
- Component List.
- Circuit Architecture.
- Schematic.
- Firmware.
- Validation Report.

IMPORTANT:
Never display future stages as completed.

Progress must be represented as dynamic backend data.

==================================================
9. SCREEN 04 — PROJECT OVERVIEW
==================================================

Purpose:
Central overview of an existing electronics project.

HEADER:

Project:
Smart Irrigation System.

Badges:
- Arduino Uno R3.
- IoT.
- Generated.
- Validated.

Actions:
- Edit Project.
- Regenerate.
- More Options.

PROJECT METRICS:

- Components.
- Connections.
- Validation.
- Firmware.

CIRCUIT PREVIEW:

Create a large realistic schematic preview containing:
- Arduino Uno.
- Soil Moisture Sensor.
- Relay Module.
- Water Pump.
- Power Supply.

Provide:
- Zoom.
- Pan.
- Fit to Screen.
- Fullscreen.

Button:
Open Circuit Designer.

PROJECT ARTIFACTS:

- Requirements.
- Architecture.
- Schematic.
- Wiring Diagram.
- Firmware.
- BOM.
- Validation Report.
- Assembly Guide.

ENGINEERING SUMMARY:

Show:
- Selected board.
- Component count.
- Connection count.
- Validation status.
- Compilation status.
- Simulation availability.

RECENT ACTIVITY:

Display a compact engineering activity timeline.

==================================================
10. SCREEN 05 — REQUIREMENTS & ARCHITECTURE
==================================================

Purpose:
Show how AI translated the original description into engineering requirements.

ORIGINAL IDEA:

Display the submitted natural-language description.

FUNCTIONAL REQUIREMENTS:

Example:

FR-01: Moisture Monitoring.
FR-02: Dry Soil Detection.
FR-03: Automatic Watering.
FR-04: Pump Protection.
FR-05: Status Indication.

Each requirement includes:
- ID.
- Title.
- Description.
- Priority.
- Status.

SYSTEM CONSTRAINTS:

Hardware:
- Arduino Uno R3.
- 5V logic.
- Available GPIO.
- Analog inputs.

Project:
- Automatic watering.
- Sensor-based operation.
- External pump power where required.

SYSTEM ARCHITECTURE:

Create a technical block diagram:

Soil Moisture Sensor
        ↓
Arduino Uno R3
        ↓
Relay Driver
        ↓
Water Pump

Also show power supply and status indicator.

AI ENGINEERING DECISIONS:

Display:
- Board selection reasoning.
- Sensor interface selection.
- Relay selection.
- Power supply requirements.
- Control logic.

ASSUMPTIONS AND WARNINGS:

Clearly separate assumptions from verified facts.

Actions:
- Edit Requirements.
- Rebuild Architecture.
- Continue to Circuit Designer.

==================================================
11. SCREEN 06 — CIRCUIT DESIGNER
==================================================

Purpose:
Primary interactive schematic editing workspace.

This should look like professional lightweight EDA software.

LAYOUT:

Top project toolbar:
- Project name.
- Save status.
- Board name.
- Undo.
- Redo.
- Save.
- Validate.
- Export.

EDITOR TOOLBAR:

- Select.
- Move.
- Wire.
- Add Component.
- Delete.
- Zoom In.
- Zoom Out.
- Fit Canvas.
- Grid Toggle.

MAIN SCHEMATIC CANVAS:

Occupy approximately 65–70% of available desktop workspace.

Display a technical grid.

Show realistic schematic symbols:
- Arduino Uno R3.
- Soil Moisture Sensor.
- Relay.
- Water Pump.
- Power Supply.
- LED.
- Supporting components.

Use labelled connection wires.

Wire colors:
- Red: Positive power.
- Black: Ground.
- Blue: Digital signal.
- Green: Analog signal.

COMPONENT LIBRARY:

Right-side panel.

Categories:
- Microcontrollers.
- Sensors.
- Actuators.
- Displays.
- Communication.
- Passive Components.
- Power Components.

COMPONENT INSPECTOR:

Display selected component properties:
- Name.
- Model.
- Pin.
- Voltage.
- Configuration.
- Connected wires.
- Editable properties.

BOTTOM PANEL:

Tabs:
- Netlist.
- Connections.
- Components.
- Validation.

AI ASSISTANT:

Contextual prompt:
"Ask AI to modify your circuit..."

Suggested actions:
- Add an LCD display.
- Change sensor input pin.
- Explain this connection.
- Check relay wiring.

==================================================
12. SCREEN 07 — WIRING DIAGRAM
==================================================

Purpose:
Show physical component-to-component wiring.

Create a large interactive-looking wiring canvas.

Components:
- Arduino Uno.
- Soil Moisture Sensor.
- Relay Module.
- DC Water Pump.
- External Power Supply.
- LED.

Show realistic board pin layouts.

Example:
- Sensor OUT → A0.
- Relay IN → D7.
- Sensor VCC → 5V.
- Sensor GND → GND.

Display:
- Power connections.
- Ground connections.
- Signal connections.

Toolbar:
- Zoom.
- Pan.
- Fit.
- Pin Labels.
- Wire Labels.
- Highlight Power.
- Fullscreen.

RIGHT INSPECTOR:

Selected connection details:
- Source.
- Source pin.
- Destination.
- Destination pin.
- Signal type.
- Voltage information.
- Status.

BOTTOM PANEL:

Connection table with:
From, Pin, To, Pin, Type, Status.

==================================================
13. SCREEN 08 — COMPONENTS & BOM
==================================================

Purpose:
Display the hardware inventory required to build the circuit.

SUMMARY:

- Total Component Types.
- Total Quantity.
- Required Components.
- Components With Warnings.

MAIN TABLE:

Columns:
- Component.
- Reference.
- Category.
- Quantity.
- Specifications.
- Required.
- Status.
- Actions.

Sample components:
- Arduino Uno R3.
- Soil Moisture Sensor.
- Relay Module.
- DC Water Pump.
- LED.
- Resistor.
- External Power Supply.
- Jumper Wires.

COMPONENT DETAILS:

- Name.
- Reference.
- Electrical specifications.
- Voltage.
- Current rating.
- Pin information.
- Connected components.
- Datasheet availability.

Unknown values must show:
Not Specified.

PROCUREMENT CHECKLIST:

- Not Acquired.
- Acquired.
- Not Available.

Actions:
- Export CSV.
- Export PDF.
- Print BOM.

==================================================
14. SCREEN 09 — ELECTRICAL VALIDATION
==================================================

Purpose:
Diagnose electrical and connection problems.

VALIDATION SUMMARY:

- Overall Status.
- Errors.
- Warnings.
- Passed Checks.
- Total Checks.

VALIDATION CATEGORIES:

- Pin Assignment.
- Voltage Compatibility.
- Power Requirements.
- Ground Connections.
- Component Compatibility.
- Connection Integrity.

DETAILED REPORT:

Example:

PASS:
Arduino A0 is assigned to the soil moisture sensor.

PASS:
Arduino D7 is assigned to the relay control input.

PASS:
Common ground connections detected.

WARNING:
Verify external supply voltage and current against pump requirements.

WARNING:
Confirm relay contact ratings.

Each result includes:
- Severity.
- Explanation.
- Affected component.
- Suggested resolution.
- View in Circuit action.

ISSUE NAVIGATION:

Clicking an issue highlights the relevant component or wire in the circuit editor.

Actions:
- Run Validation.
- Export Report.
- Continue to Firmware.

==================================================
15. SCREEN 10 — FIRMWARE EDITOR
==================================================

Purpose:
Provide an embedded development environment for generated Arduino code.

Use a professional IDE-inspired layout.

LEFT FILE EXPLORER:

- smart_irrigation.ino.
- config.h.
- README.md.
- libraries.txt.

CENTER CODE EDITOR:

Create a large syntax-highlighted editor.

Show:
- Line numbers.
- Syntax highlighting.
- Indentation.
- Code folding.
- Active line.
- Scrollbar.

Use monospace typography.

RIGHT HARDWARE REFERENCE:

- Arduino Uno R3.
- Soil Sensor → A0.
- Relay → D7.
- Serial Monitor → 9600 baud.

AI CODING ASSISTANT:

- Explain selected code.
- Add sensor calibration.
- Change watering threshold.
- Add serial debugging.
- Improve pump protection.

TOP ACTIONS:

- Save.
- Compile.
- Download.
- More Options.

BOTTOM STATUS BAR:

- Language.
- Board.
- Encoding.
- Cursor position.
- Compilation status.

==================================================
16. SCREEN 11 — COMPILATION RESULTS
==================================================

Purpose:
Display actual Arduino CLI build results.

BUILD STATUS:

- Successful / Failed.
- Board.
- Platform.
- Compiler.
- Build Duration.
- Errors.
- Warnings.

BUILD ARTIFACTS:

- Firmware HEX.
- ELF File.
- Build Metadata.
- Memory Report.

COMPILER OUTPUT:

Create a readable terminal-style output panel.

Example:

Compiling sketch...
Resolving libraries...
Compiling smart_irrigation.ino...
Linking firmware...
Generating HEX file...

SUCCESS: Compilation completed.

DIAGNOSTICS:

Show errors and warnings with:
- Severity.
- File.
- Line number.
- Explanation.
- Suggested fix.

MEMORY USAGE:

- Flash Used.
- Flash Available.
- SRAM Used.
- SRAM Available.

BUILD HISTORY:

Show previous compilation attempts.

IMPORTANT:
Compilation success does not mean the physical circuit has been tested.

==================================================
17. SCREEN 12 — SIMULATION WORKSPACE
==================================================

Purpose:
Provide electrical simulation and waveform analysis.

Powered by ngspice.

LAYOUT:

LEFT SIMULATION SETTINGS:

- Analysis Type.
- Transient Analysis.
- DC Operating Point.
- AC Analysis.
- Start Time.
- Stop Time.
- Time Step.
- Solver Settings.

CENTER WAVEFORM VIEWER:

Large engineering graph.

Show:
- Voltage vs Time.
- Current vs Time.
- Supported signal measurements.

Graph controls:
- Zoom.
- Pan.
- Fit to View.
- Cursor Measurement.
- Legend.

RIGHT MEASUREMENTS:

- Maximum Voltage.
- Minimum Voltage.
- Average Voltage.
- Peak Current.
- RMS Voltage.

CIRCUIT MODEL:

Display a supported electrical simulation model.

SIMULATION LOG:

Show actual execution messages.

IMPORTANT LIMITATION:

ngspice simulates supported electrical circuit behavior.

It does not execute Arduino firmware or emulate the Arduino microcontroller.

Firmware compilation and electrical simulation are separate operations.

Clearly distinguish sample values from actual simulation results.

==================================================
18. SCREEN 13 — ASSEMBLY GUIDE
==================================================

Purpose:
Guide users through physical circuit assembly.

ASSEMBLY PROGRESS:

- Completed Steps.
- Total Steps.
- Progress Bar.
- Estimated Assembly Time.
- Difficulty.

REQUIRED COMPONENTS:

Show component illustrations and quantities.

ASSEMBLY TIMELINE:

01. Prepare Components.
02. Prepare Arduino Board.
03. Connect Soil Moisture Sensor.
04. Connect Relay Module.
05. Connect Water Pump.
06. Connect Status Indicator.
07. Perform Final Inspection.

Each step includes:
- Step number.
- Title.
- Description.
- Required components.
- Connection instructions.
- Wiring diagram preview.
- Completion checkbox.

SAFETY CHECKLIST:

- Verify voltage and polarity.
- Check relay contact ratings.
- Avoid powering pumps directly from GPIO.
- Check exposed conductors.
- Verify external power supply.

==================================================
19. SCREEN 14 — VERSION HISTORY
==================================================

Purpose:
Track modifications and restore historical project versions.

CURRENT VERSION:

Example:
v1.4 — Pump Protection Update.

VERSION TIMELINE:

- v1.4 — Pump Protection Update.
- v1.3 — Added Status Indicator.
- v1.2 — Electrical Validation Fixes.
- v1.1 — Initial Circuit Design.
- v1.0 — Project Created.

Each version shows:
- Version number.
- Name.
- Date.
- Description.
- Author.
- Validation status.

VERSION COMPARISON:

Compare:
- Requirements.
- Components.
- Circuit Connections.
- Firmware.
- Validation Results.

Display Added, Removed, and Modified states.

RESTORE:

Allow restoration of an earlier snapshot.

Restoration should create a new current snapshot and preserve historical versions.

==================================================
20. SCREEN 15 — EXPORT CENTER
==================================================

Purpose:
Centralized export interface.

EXPORT CATEGORIES:

CIRCUIT DESIGN:
- Schematic PDF.
- Schematic SVG.
- Netlist TXT.
- Wiring Diagram.
- KiCad Project Files.

FIRMWARE:
- Arduino Source.
- Compiled Firmware HEX.
- Build Log.

DOCUMENTATION:
- BOM CSV.
- Assembly Guide PDF.
- Validation Report PDF.
- Requirements PDF.

COMPLETE PROJECT PACKAGE:

Create a prominent export card.

Description:
"Download your complete electronics project with circuit design, firmware, and engineering documentation."

Include:
- Schematic.
- Netlist.
- Wiring Diagram.
- Source Code.
- Compiled Firmware if available.
- BOM.
- Assembly Guide.
- Validation Report.
- Project Metadata.

Primary action:
Download Complete Project.

EXPORT CONFIGURATION:

Selectable artifact options.

EXPORT HISTORY:

Show previous exports with:
- Name.
- Format.
- Version.
- Date.
- Status.
- Download action.

==================================================
21. SCREEN 16 — HARDWARE CATALOGUE
==================================================

Purpose:
Browse available electronic components independently of projects.

SEARCH:

"Search components, boards, models, or specifications..."

FILTERS:

- All.
- Development Boards.
- Sensors.
- Actuators.
- Displays.
- Communication.
- Passive Components.
- Power Components.

DEVELOPMENT BOARDS:

- Arduino Uno R3.
- Arduino Nano Classic.
- Arduino Mega 2560.
- Arduino Leonardo.

COMPONENT CATEGORIES:

Sensors:
- LDR.
- HC-SR04.
- IR Sensor.
- DHT11.
- DHT22.
- Soil Moisture Sensor.

Actuators:
- Relay.
- Servo Motor.
- DC Motor.
- Buzzer.

Displays:
- LCD.
- I2C LCD.
- OLED.

Communication:
- HC-05.
- ESP8266 ESP-01.

Passive:
- LED.
- Resistor.
- Capacitor.
- Diode.
- Transistor.
- MOSFET.

Controls:
- Push Button.

COMPONENT DETAIL PANEL:

Show:
- Component illustration.
- Name.
- Specifications.
- Pin configuration.
- Voltage.
- Interface.
- Compatibility.
- Datasheet availability.

Action:
Add to Project.

Do not invent specifications.

==================================================
22. SCREEN 17 — TEMPLATES LIBRARY
==================================================

Purpose:
Discover and create projects using predefined engineering templates.

FEATURED TEMPLATE:

Smart Irrigation System.

Show:
- Circuit preview.
- Board.
- Components.
- Difficulty.
- Description.

TEMPLATE GRID:

01. Smart Streetlight.
02. Smart Irrigation.
03. Climate Monitor.
04. Parking Sensor.
05. IR Obstacle Gate.
06. Bluetooth Relay Controller.
07. Dual-Motor Robot Driver.
08. Wi-Fi Greenhouse Sensor Node.

FILTERS:

- All Templates.
- IoT.
- Robotics.
- Home Automation.
- Sensor Systems.
- Industrial Automation.

TEMPLATE DETAILS:

- Project Overview.
- Functional Requirements.
- Required Hardware.
- Circuit Schematic Availability.
- Wiring Diagram Availability.
- Firmware Availability.
- BOM Availability.
- Validation Status.

USE TEMPLATE:

Allow users to:
- Enter a project name.
- Select a board.
- Configure optional modifications.
- Create Project from Template.

==================================================
23. SCREEN 18 — SETTINGS
==================================================

Purpose:
Global application configuration.

SETTINGS NAVIGATION:

- Profile.
- General.
- Appearance.
- AI Configuration.
- Engineering Tools.
- Storage.
- Notifications.
- About.

PROFILE:

- Profile Picture.
- Display Name.
- Email.
- Account Type.

GENERAL:

- Default Project Board.
- Default Category.
- Autosave.
- Confirm Before Deleting.
- Default Export Format.
- Language.

APPEARANCE:

- Light Mode.
- Dark Mode.
- System Default.

Use Arctic White as the default theme.

AI CONFIGURATION:

Primary Provider:
Groq.

Fallback Provider:
NVIDIA.

Fields:
- Provider.
- Model.
- API Key Configuration.
- Connection Status.
- Test Connection.

Never expose actual API keys in the client.

ENGINEERING TOOLS:

- Arduino CLI.
- KiCad CLI.
- ngspice.

Show:
- Tool availability.
- Version.
- Configuration status.

STORAGE:

- Storage Provider.
- Usage.
- Artifact Storage.
- Available Space.

NOTIFICATIONS:

- Project Generation.
- Compilation.
- Simulation.
- Validation Warnings.
- Application Updates.

ABOUT:

- Application Version.
- Backend Status.
- Documentation.
- Open Source Repository.

DANGER ZONE:

- Clear Local Cache.
- Delete Project Data.
- Sign Out.

Use confirmation dialogs for destructive actions.

==================================================
24. REUSABLE COMPONENT SYSTEM
==================================================

Create a unified component library.

GLOBAL COMPONENTS:

- Application Sidebar.
- Workspace Sidebar.
- Top Header.
- Breadcrumb.
- User Avatar.
- Search Input.
- Notification Button.
- Theme Switcher.
- Primary Button.
- Secondary Button.
- Icon Button.
- Dropdown.
- Text Input.
- Text Area.
- Checkbox.
- Radio Button.
- Toggle.
- Tabs.
- Tooltip.
- Modal.
- Confirmation Dialog.
- Toast Notification.
- Status Badge.
- Empty State.
- Loading State.
- Error State.

ENGINEERING COMPONENTS:

- Component Card.
- Board Selection Card.
- Component Inspector.
- Circuit Canvas.
- Wiring Canvas.
- Netlist Viewer.
- Code Editor.
- Terminal Output.
- Waveform Viewer.
- Validation Result.
- Engineering Timeline.
- Assembly Step Card.
- Version Timeline.
- Export Artifact Card.

All components must share:
- Consistent spacing.
- Consistent typography.
- Consistent border radius.
- Consistent interaction states.
- Consistent color usage.

==================================================
25. INTERACTION AND NAVIGATION DESIGN
==================================================

The entire application should have a coherent navigation flow.

PRIMARY USER FLOW:

Dashboard
    ↓
Create Project
    ↓
Generation Progress
    ↓
Project Overview
    ↓
Requirements & Architecture
    ↓
Circuit Designer
    ↓
Wiring Diagram
    ↓
Components & BOM
    ↓
Electrical Validation
    ↓
Firmware Editor
    ↓
Compilation Results
    ↓
Simulation Workspace
    ↓
Assembly Guide
    ↓
Version History
    ↓
Export Center

Global navigation should remain accessible.

Users must also be able to navigate directly between workspace sections.

Use clickable buttons, tabs, navigation items, drawers, dropdowns, and modals where appropriate.

Do not make every page a static presentation.

Create clear interaction affordances.

==================================================
26. RESPONSIVE WEB DESIGN
==================================================

IMPORTANT:
This is a responsive WEBSITE.

Do not design it as a native mobile application.

DESKTOP:

- Persistent left sidebar.
- Full-width content workspace.
- Multi-column layouts.
- Large engineering canvases.
- Dockable or collapsible side panels.
- Professional desktop toolbar.

TABLET:

- Collapsible sidebar.
- Responsive cards.
- Adaptable engineering panels.
- Preserve important editing controls.

MOBILE:

- Compact navigation drawer.
- Single-column content.
- Full-width cards.
- Responsive tables.
- Bottom sheets for inspectors and settings.
- Zoomable schematic and waveform canvases.

Do not simply shrink desktop layouts.

The interface must adapt intelligently to available screen width.

==================================================
27. DARK MODE
==================================================

The default design is Arctic White.

Also establish a dark theme using the same component hierarchy and layout.

Dark mode should use:
- Deep navy/charcoal surfaces.
- High-contrast readable text.
- Blue primary actions.
- Cyan AI interactions.
- Appropriate success, warning, and error colors.

Do not redesign the application when switching themes.

Only the design tokens and surfaces should change.

==================================================
28. ENGINEERING ACCURACY AND DATA PRESENTATION
==================================================

This is extremely important.

Do not create misleading engineering interfaces.

Rules:

1. Do not show unsupported hardware components.

2. Do not invent component electrical specifications.

3. Do not claim unknown specifications are verified.

4. Do not imply that firmware compilation executes code on an Arduino board.

5. Do not imply that ngspice executes Arduino firmware.

6. Clearly distinguish electrical simulation from firmware compilation.

7. Show validation warnings separately from errors.

8. Show unavailable artifacts as unavailable rather than downloadable.

9. Use realistic engineering diagrams rather than decorative circuit images.

10. Show progress and statuses as dynamic data.

11. Design success, failure, loading, warning, and empty states.

12. Make engineering information readable and technically structured.

==================================================
29. VISUAL QUALITY REQUIREMENTS
==================================================

The final application should look like a professional engineering SaaS platform.

Prioritize:

- Excellent information hierarchy.
- Precise alignment.
- Clean spacing.
- Consistent sidebar dimensions.
- Consistent card styling.
- Readable tables.
- Large technical workspaces.
- High-quality schematic representations.
- Clear status indicators.
- Minimal unnecessary decoration.

Avoid:
- Generic AI dashboards.
- Excessive rounded cards.
- Huge empty spaces.
- Random gradients.
- Excessive floating action buttons.
- Too many badges.
- Inconsistent page headers.
- Inconsistent navigation.
- Decorative circuit-board backgrounds.
- Fake engineering visualizations.

The circuit editor, wiring editor, code editor, and simulation viewer must feel like genuine engineering tools.

==================================================
30. FINAL DESIGN INSTRUCTIONS
==================================================

Redesign the existing Stitch website as one complete application.

Reuse and improve the existing designs wherever possible.

Do not create an unrelated new visual identity.

Keep the Arctic White design system consistent across every page.

Make sure the 18 screens share the same:
- Navigation.
- Typography.
- Colors.
- Buttons.
- Cards.
- Tables.
- Form elements.
- Interaction patterns.
- Responsive behavior.

Prioritize desktop web experience while supporting tablet and mobile browsers.

The result should be a polished, production-quality design foundation for Prompt-to-Circuit AI.

FINAL GOAL:

A complete, unified, responsive engineering web application where users can describe electronics projects, generate circuits, inspect wiring, validate hardware, edit firmware, compile code, simulate supported electrical behavior, assemble hardware, manage versions, and export engineering deliverables.

Do not treat this as a collection of separate landing pages.

Treat it as one integrated engineering product.