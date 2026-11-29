import XCTest

/// A walk through the app the way a child would use it.
final class ColorByNumbersUITests: XCTestCase {
    private var app: XCUIApplication!

    override func setUpWithError() throws {
        continueAfterFailure = false
        app = XCUIApplication()
        // Start every run from an empty, temporary store.
        app.launchArguments = ["-uiTesting"]
        app.launch()
    }

    /// The palette chip for a color, whatever its remaining count.
    private func chip(_ number: Int) -> XCUIElement {
        app.buttons.matching(NSPredicate(format: "label BEGINSWITH %@", "Color \(number),")).firstMatch
    }

    @MainActor
    func testOpeningAPictureAndComingBack() throws {
        let cat = app.buttons["Cat"]
        XCTAssertTrue(cat.waitForExistence(timeout: 10), "The gallery should list the bundled pictures")
        cat.tap()

        let home = app.buttons["Back to pictures"]
        XCTAssertTrue(home.waitForExistence(timeout: 5), "Tapping a picture should open the coloring screen")
        XCTAssertTrue(app.buttons["Show me where"].exists)
        XCTAssertTrue(app.buttons["See the whole picture"].exists)

        // The first color is in hand, and the others are waiting.
        XCTAssertTrue(chip(1).isSelected)
        XCTAssertTrue(chip(2).exists)

        home.tap()
        XCTAssertTrue(cat.waitForExistence(timeout: 5), "The house button should return to the gallery")
    }

    @MainActor
    func testChoosingAnotherColor() throws {
        let cat = app.buttons["Cat"]
        XCTAssertTrue(cat.waitForExistence(timeout: 10))
        cat.tap()

        let second = chip(2)
        XCTAssertTrue(second.waitForExistence(timeout: 5))
        XCTAssertFalse(second.isSelected)

        second.tap()

        XCTAssertTrue(second.isSelected)
        XCTAssertFalse(chip(1).isSelected)
    }

    @MainActor
    func testSettingsOpenAndClose() throws {
        let settings = app.buttons["Settings"]
        XCTAssertTrue(settings.waitForExistence(timeout: 10))
        settings.tap()

        XCTAssertTrue(app.switches["Sound effects"].waitForExistence(timeout: 5))

        app.buttons["Done"].tap()
        XCTAssertTrue(app.buttons["Cat"].waitForExistence(timeout: 5))
    }
}
