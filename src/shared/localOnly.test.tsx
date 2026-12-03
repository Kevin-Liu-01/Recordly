import { existsSync, readdirSync, readFileSync, statSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { renderToStaticMarkup } from "react-dom/server";
import ts from "typescript";
import { describe, expect, it, vi } from "vitest";
import { ErrorReportButton } from "@/components/feedback/ErrorReportButton";
import { normalizeExportPreferences } from "@/components/video-editor/exportPreferences";
import { LOCAL_ONLY } from "./localOnly";

vi.mock("electron", () => ({ ipcMain: { handle: vi.fn() } }));

const root = fileURLToPath(new URL("../..", import.meta.url));

// Modules whose UI this fork never shows. Their components may render only
// behind a LOCAL_ONLY check, except inside these modules themselves.
const REMOVED_MODULES = [
	"src/components/announcements/",
	"src/components/billing/",
	"src/components/video-editor/cloud/",
	"src/components/auth/AccountSettings",
	"src/components/auth/RecordlyAccountMenu",
	"src/components/auth/RecordlySignInDialog",
	"src/components/feedback/FeedbackDialog",
	"src/components/video-editor/dashboard/AppUpdateSettings",
	"src/components/video-editor/dashboard/AppVersionPicker",
	"src/components/video-editor/dashboard/DashboardAnnouncements",
	"src/components/video-editor/dashboard/RecentSharedVideos",
	"src/components/video-editor/dashboard/SettingsSidebarFooter",
	"src/components/video-editor/dashboard/SidebarCards",
	"src/components/video-editor/layout/AppUpdateButton",
	"src/components/video-editor/layout/PublishDestinationIcons",
];

// The editor reads plan state from this provider. Without an account it holds
// nothing and makes no requests, so it stays mounted.
const KEPT_COMPONENTS = new Set(["BillingProvider"]);

// Labels of entry points written inline rather than as a removed component.
const REMOVED_LABELS = [
	"ui.sharedLinks",
	"ui.localOnly",
	"ui.share",
	"common.feedback.trigger",
	"billing.upgradeButtonLabel",
	"upgradeShort",
];

const withoutExtension = (file: string) => file.replace(/\.(tsx?|jsx?)$/, "");
const isRemoved = (modulePath: string) =>
	REMOVED_MODULES.some((entry) =>
		entry.endsWith("/") ? modulePath.startsWith(entry) : modulePath === entry,
	);

function sourceFiles(directory: string): string[] {
	return readdirSync(path.join(root, directory)).flatMap((name) => {
		const relative = `${directory}/${name}`;
		if (statSync(path.join(root, relative)).isDirectory()) return sourceFiles(relative);
		return /\.tsx?$/.test(name) && !/\.(test|spec)\.tsx?$/.test(name) ? [relative] : [];
	});
}

function resolveImport(file: string, specifier: string): string | null {
	if (specifier.startsWith("@/")) return withoutExtension(`src/${specifier.slice(2)}`);
	if (specifier.startsWith(".")) {
		return withoutExtension(path.posix.join(path.posix.dirname(file), specifier));
	}
	return null;
}

const unwrap = (expression: ts.Expression): ts.Expression =>
	ts.isParenthesizedExpression(expression) ? unwrap(expression.expression) : expression;

function operands(expression: ts.Expression, operator: ts.SyntaxKind): ts.Expression[] {
	const node = unwrap(expression);
	return ts.isBinaryExpression(node) && node.operatorToken.kind === operator
		? [...operands(node.left, operator), ...operands(node.right, operator)]
		: [node];
}

const isLocalOnly = (node: ts.Expression) => ts.isIdentifier(node) && node.text === "LOCAL_ONLY";
const isNotLocalOnly = (node: ts.Expression) =>
	ts.isPrefixUnaryExpression(node) &&
	node.operator === ts.SyntaxKind.ExclamationToken &&
	isLocalOnly(unwrap(node.operand));
const requiresUpstream = (condition: ts.Expression) =>
	operands(condition, ts.SyntaxKind.AmpersandAmpersandToken).some(isNotLocalOnly);
const allowsLocalOnly = (condition: ts.Expression) =>
	operands(condition, ts.SyntaxKind.BarBarToken).some(isLocalOnly);
const returns = (statement: ts.Statement) =>
	ts.isReturnStatement(statement) ||
	(ts.isBlock(statement) && statement.statements.some(ts.isReturnStatement));

/** True when the node renders only after a LOCAL_ONLY check has ruled this fork out. */
function isGuarded(node: ts.Node): boolean {
	for (let child = node, parent = node.parent; parent; child = parent, parent = parent.parent) {
		if (
			ts.isBinaryExpression(parent) &&
			parent.operatorToken.kind === ts.SyntaxKind.AmpersandAmpersandToken &&
			parent.right === child &&
			requiresUpstream(parent.left)
		)
			return true;
		if (ts.isConditionalExpression(parent)) {
			if (parent.whenTrue === child && requiresUpstream(parent.condition)) return true;
			if (parent.whenFalse === child && allowsLocalOnly(parent.condition)) return true;
		}
		if (ts.isBlock(parent) && parent.parent && ts.isFunctionLike(parent.parent)) {
			const earlier = parent.statements.slice(
				0,
				parent.statements.indexOf(child as ts.Statement),
			);
			if (
				earlier.some(
					(statement) =>
						ts.isIfStatement(statement) &&
						allowsLocalOnly(statement.expression) &&
						returns(statement.thenStatement),
				)
			)
				return true;
		}
	}
	return false;
}

/** Removed components and entry point labels that would render in this fork. */
function unguardedSurfaces(file: string): string[] {
	const text = readFileSync(path.join(root, file), "utf8");
	const source = ts.createSourceFile(file, text, ts.ScriptTarget.Latest, true);
	const removedNames = new Set<string>();
	for (const statement of source.statements) {
		if (!ts.isImportDeclaration(statement) || !ts.isStringLiteral(statement.moduleSpecifier))
			continue;
		const resolved = resolveImport(file, statement.moduleSpecifier.text);
		const clause = statement.importClause;
		if (!resolved || !isRemoved(resolved) || !clause) continue;
		if (clause.name) removedNames.add(clause.name.text);
		const bindings = clause.namedBindings;
		if (bindings && ts.isNamespaceImport(bindings)) removedNames.add(bindings.name.text);
		if (bindings && ts.isNamedImports(bindings))
			for (const element of bindings.elements) removedNames.add(element.name.text);
	}
	for (const name of KEPT_COMPONENTS) removedNames.delete(name);

	const found: string[] = [];
	const where = (node: ts.Node) =>
		`${file}:${source.getLineAndCharacterOfPosition(node.getStart()).line + 1}`;
	const visit = (node: ts.Node) => {
		if (ts.isJsxOpeningElement(node) || ts.isJsxSelfClosingElement(node)) {
			let tag: ts.Expression = node.tagName;
			while (ts.isPropertyAccessExpression(tag)) tag = tag.expression;
			if (ts.isIdentifier(tag) && removedNames.has(tag.text) && !isGuarded(node))
				found.push(`${where(node)} renders <${tag.text}>`);
		}
		if (ts.isCallExpression(node)) {
			const [first] = node.arguments;
			if (
				first &&
				ts.isStringLiteralLike(first) &&
				REMOVED_LABELS.includes(first.text) &&
				!isGuarded(node)
			)
				found.push(`${where(node)} shows "${first.text}"`);
		}
		ts.forEachChild(node, visit);
	};
	visit(source);
	return found;
}

describe("LOCAL_ONLY", () => {
	it("is on in this fork", () => {
		expect(LOCAL_ONLY).toBe(true);
	});

	it("names only modules that still exist", () => {
		const missing = REMOVED_MODULES.filter((entry) =>
			entry.endsWith("/")
				? !existsSync(path.join(root, entry))
				: !["tsx", "ts"].some((extension) =>
						existsSync(path.join(root, `${entry}.${extension}`)),
					),
		);
		expect(missing).toEqual([]);
	});

	it("keeps every account and promotional surface behind the check", () => {
		const files = sourceFiles("src").filter(
			(file) =>
				!file.startsWith("src/dev/") &&
				!file.startsWith("src/i18n/") &&
				!isRemoved(withoutExtension(file)),
		);
		expect(files.flatMap(unguardedSurfaces)).toEqual([]);
	});

	it("drops error reports to upstream", () => {
		expect(renderToStaticMarkup(<ErrorReportButton error="Export failed" />)).toBe("");
	});

	it("opens on the permissions check without the reveal", () => {
		const windows = readFileSync(path.join(root, "electron/windows.ts"), "utf8");
		const main = readFileSync(path.join(root, "electron/main.ts"), "utf8");
		expect(windows).toContain(
			"const permissionsOnly = LOCAL_ONLY || options?.permissionsOnly === true;",
		);
		expect(main).toMatch(
			/function claimFirstRunIntro\(\) \{\s+(\/\/.*\s+)*if \(LOCAL_ONLY\) return false;/,
		);
	});

	it("saves exports to the device instead of a share link", () => {
		expect(normalizeExportPreferences({ publishDestination: "link" }).publishDestination).toBe(
			"local",
		);
	});

	it("never updates itself from upstream releases", () => {
		const updater = readFileSync(path.join(root, "electron/updater.ts"), "utf8");
		expect(updater).toContain("const AUTO_UPDATES_DISABLED = LOCAL_ONLY;");
	});

	it("never fetches announcements", async () => {
		const { ipcMain } = await import("electron");
		const { registerAnnouncementHandlers } = await import(
			"../../electron/ipc/register/announcements"
		);
		const fetchSpy = vi.spyOn(globalThis, "fetch");
		registerAnnouncementHandlers();
		const handler = vi
			.mocked(ipcMain.handle)
			.mock.calls.find(([channel]) => channel === "announcements:get")?.[1];
		await expect(handler?.({} as Electron.IpcMainInvokeEvent)).resolves.toBeNull();
		expect(fetchSpy).not.toHaveBeenCalled();
	});
});
