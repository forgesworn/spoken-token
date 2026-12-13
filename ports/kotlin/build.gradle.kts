plugins {
    kotlin("jvm") version "2.4.10"
    `java-library`
    `maven-publish`
}
group = "dev.forgesworn"
version = "0.1.0"
repositories { mavenCentral() }
kotlin { jvmToolchain(17) }
java { withSourcesJar() }
dependencies {
    testImplementation(kotlin("test-junit"))
    testImplementation("org.json:json:20250517")
}
tasks.test { inputs.dir("../../conformance") }
publishing {
    publications {
        create<MavenPublication>("spokenToken") { from(components["java"]) }
    }
}

tasks.jar { from("../../LICENSE") { into("META-INF") } }
