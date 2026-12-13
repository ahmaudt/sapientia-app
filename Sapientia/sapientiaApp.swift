//
//  sapientiaApp.swift
//  sapientia
//
//  Created by Ali Waseem on 2024-10-06.
//

import AppIntents
import BackgroundTasks
import SwiftData
import SwiftUI

@MainActor private let container: ModelContainer = {
  do {
    let container = try ModelContainer(
      for: BlockedProfileSession.self,
      BlockedProfiles.self
    )
    // Temporary backfill for users upgrading from the legacy NFC/QR fields.
    // Remove this in the next app version once the installed base has migrated.
    try PhysicalUnblockMigrationHelper.migrateOldPhysicalUnblockFields(
      in: container.mainContext
    )
    return container
  } catch {
    fatalError("Couldn't create ModelContainer: \(error)")
  }
}()

@main
struct sapientiaApp: App {
  @StateObject private var requestAuthorizer = RequestAuthorizer()
  @StateObject private var navigationManager = NavigationManager()
  @StateObject private var nfcWriter = NFCWriter()
  @StateObject private var ratingManager = RatingManager()

  // Singletons for shared functionality
  @StateObject private var startegyManager = StrategyManager.shared
  @StateObject private var liveActivityManager = LiveActivityManager.shared
  @StateObject private var themeManager = ThemeManager.shared
  @StateObject private var alertsManager = AlertsManager.shared

  // Interface appearance: content screens follow this; the rite keeps steel.
  @AppStorage(AppearanceSetting.storageKey) private var appearanceRaw =
    AppearanceSetting.system.rawValue

  init() {
    TimersUtil.registerBackgroundTasks()

    let asyncDependency: @Sendable () async -> (ModelContainer) = {
      @MainActor in
      return container
    }
    AppDependencyManager.shared.add(
      key: "ModelContainer",
      dependency: asyncDependency
    )
  }

  var body: some Scene {
    WindowGroup {
      HomeView()
        // The ground runs under the status bar; without this the window shows white there.
        .background(SapientiaTheme.background.ignoresSafeArea())
        // Anything not given a face of its own (fields, pickers, system
        // controls' labels) reads in Garamond with steel controls.
        .font(.sapientiaBody(17))
        .tint(SapientiaTheme.accent700)
        .onOpenURL { url in
          handleUniversalLink(url)
        }
        .onContinueUserActivity(NSUserActivityTypeBrowsingWeb) {
          userActivity in
          guard let url = userActivity.webpageURL else {
            return
          }
          handleUniversalLink(url)

        }
        .environmentObject(requestAuthorizer)
        .environmentObject(alertsManager)
        .environmentObject(startegyManager)
        .environmentObject(navigationManager)
        .environmentObject(nfcWriter)
        .environmentObject(ratingManager)
        .environmentObject(liveActivityManager)
        .environmentObject(themeManager)
        // Content screens follow the stored Light / Dark / System setting;
        // ritual screens draw their own steel accent-900 ground regardless.
        .preferredColorScheme(
          (AppearanceSetting(rawValue: appearanceRaw) ?? .system).colorScheme
        )
        .tint(SapientiaTheme.accent)
    }
    .modelContainer(container)
  }

  private func handleUniversalLink(_ url: URL) {
    navigationManager.handleLink(url)
  }
}
