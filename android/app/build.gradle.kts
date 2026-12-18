import java.util.Properties

plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}

// Signing: keystore.properties beside this project (never published) names the key that signs every version.
// Android installs an update only when it is signed by the same key, so keep the key and its passwords safe.
val keyProps = Properties().apply {
    val f = rootProject.file("keystore.properties")
    if (f.exists()) f.inputStream().use { load(it) }
}

android {
    namespace = "com.vittorionetti.atlas.launcher"
    compileSdk = 35

    defaultConfig {
        applicationId = "com.vittorionetti.atlas.launcher"
        minSdk = 30
        targetSdk = 35
        versionCode = (project.property("atlasVersionCode") as String).toInt()
        versionName = project.property("atlasVersionName") as String
        // Where new versions come from (Settings, Version and updates): this GitHub repository's releases.
        buildConfigField("String", "RELEASES", "\"" + (project.property("atlasReleases") as String) + "\"")
    }

    signingConfigs {
        if (keyProps.getProperty("storeFile") != null) create("release") {
            storeFile = file(keyProps.getProperty("storeFile"))
            storePassword = keyProps.getProperty("storePassword")
            keyAlias = keyProps.getProperty("keyAlias")
            keyPassword = keyProps.getProperty("keyPassword")
        }
    }

    buildTypes {
        release {
            isMinifyEnabled = false
            signingConfig = signingConfigs.findByName("release")
        }
    }

    buildFeatures { buildConfig = true }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    kotlinOptions { jvmTarget = "17" }

    sourceSets["main"].assets.srcDir(layout.buildDirectory.dir("generated/atlasAssets"))
}

// The page, its fonts and your settings go into the app at build time:
//   web/                     the launcher's page
//   fonts/                   IBM Plex (SIL Open Font License)
//   rules.json               how apps are placed in your categories (else rules.example.json)
//   launcher.json            your own settings, kept on the phone the first time it runs (else launcher.example.json)
// A public build (gradlew -PatlasPublic=true, build.ps1 -Public) always takes the two examples, so it carries nobody's settings.
val launcherDir = rootProject.projectDir.parentFile
val isPublic = (project.findProperty("atlasPublic") as String?) == "true"
fun own(name: String, example: String) = File(launcherDir, name).takeIf { !isPublic && it.exists() } ?: File(launcherDir, example)
val copyAtlasAssets by tasks.registering(Copy::class) {
    into(layout.buildDirectory.dir("generated/atlasAssets"))
    from(File(launcherDir, "web")) { into("web") }
    from(File(launcherDir, "fonts")) { include("*.woff2", "OFL.txt"); into("web/fonts") }
    from(own("rules.json", "rules.example.json")) { rename { "rules.json" }; into("web") }
    from(own("launcher.json", "launcher.example.json")) { rename { "launcher.json" } }
    inputs.property("atlasPublic", isPublic)
}
tasks.named("preBuild") { dependsOn(copyAtlasAssets) }
