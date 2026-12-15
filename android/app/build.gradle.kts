plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}
val readerAssets = layout.buildDirectory.dir("generated/readerAssets")
val syncStory by tasks.registering(Sync::class) {
    val story = rootProject.file("../Story.html")
    val chime = rootProject.file("../LastChime/LastChime.lantern")
    from(story, chime)
    into(readerAssets)
    doFirst { check(story.isFile && chime.isFile) }
}
android {
    namespace = "studio.lantern.reader"
    compileSdk = 35
    defaultConfig {
        applicationId = "studio.lantern.reader"
        minSdk = 26
        targetSdk = 35
        // Reserve two digits for revisions between planned patches.
        versionCode = 15901
        versionName = "0.159.1"
    }
    sourceSets.getByName("main").assets.srcDir(readerAssets)
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_1_8
        targetCompatibility = JavaVersion.VERSION_1_8
    }
    kotlinOptions { jvmTarget = "1.8" }
}
tasks.named("preBuild").configure { dependsOn(syncStory) }
