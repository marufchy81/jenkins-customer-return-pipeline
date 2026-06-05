// ═══════════════════════════════════════════════════════════════
// Jenkins Declarative Pipeline — Customer Return Policy Service
// ═══════════════════════════════════════════════════════════════
// Required Jenkins credentials:
//   DOCKER_REGISTRY_CREDENTIALS  → Docker Hub / ECR / GCR credentials
//   KUBECONFIG_CREDENTIALS       → kubeconfig secret file (for deploy stage)
//
// Required Jenkins plugins:
//   Pipeline, Docker Pipeline, Credentials Binding, JUnit, Cobertura

pipeline {

    agent any

    // ── Global environment ─────────────────────────────────────────────────
    environment {
        SERVICE_NAME    = "return-policy-service"
        IMAGE_REPO      = "your-org/${SERVICE_NAME}"          // ← change this
        DOCKER_REGISTRY = "registry.hub.docker.com"           // ← change this
        IMAGE_TAG       = "${env.GIT_COMMIT?.take(7) ?: 'latest'}"
        FULL_IMAGE      = "${IMAGE_REPO}:${IMAGE_TAG}"
        LATEST_IMAGE    = "${IMAGE_REPO}:latest"
        PYTHON_VERSION  = "3.12"
        PORT            = "8000"
    }

    options {
        timestamps()
        timeout(time: 30, unit: 'MINUTES')
        buildDiscarder(logRotator(numToKeepStr: '20'))
        disableConcurrentBuilds()
    }

    // ── Stages ─────────────────────────────────────────────────────────────
    stages {

        // ── 1. Checkout ────────────────────────────────────────────────────
        stage('Checkout') {
            steps {
                checkout scm
                echo "🔍 Branch: ${env.BRANCH_NAME} | Commit: ${env.GIT_COMMIT}"
            }
        }

        // ── 2. Setup Python environment ────────────────────────────────────
        stage('Setup') {
            steps {
                sh """
                    python${PYTHON_VERSION} -m venv .venv
                    . .venv/bin/activate
                    pip install --upgrade pip
                    pip install -r requirements.txt
                    pip install -r requirements-dev.txt
                """
            }
        }

        // ── 3. Lint ────────────────────────────────────────────────────────
        stage('Lint') {
            steps {
                sh """
                    . .venv/bin/activate
                    pip install flake8 --quiet
                    flake8 app/ --max-line-length=110 --exclude=__pycache__ \
                        --format='%(path)s:%(row)d:%(col)d: %(code)s %(text)s'
                """
            }
        }

        // ── 4. Unit Tests + Coverage ───────────────────────────────────────
        stage('Test') {
            steps {
                sh """
                    . .venv/bin/activate
                    pytest tests/ -v \
                        --cov=app \
                        --cov-report=xml:coverage.xml \
                        --cov-report=term-missing \
                        --junitxml=test-results.xml \
                        --cov-fail-under=80
                """
            }
            post {
                always {
                    // Publish JUnit test results
                    junit 'test-results.xml'
                    // Publish coverage (requires Cobertura plugin)
                    cobertura coberturaReportFile: 'coverage.xml',
                              onlyStable: false,
                              failUnhealthy: false,
                              lineCoverageTargets: '80, 70, 60'
                }
            }
        }

        // ── 5. Security Scan ───────────────────────────────────────────────
        stage('Security Scan') {
            steps {
                sh """
                    . .venv/bin/activate
                    pip install safety --quiet
                    safety check -r requirements.txt --json > safety-report.json || true
                    cat safety-report.json
                """
            }
            post {
                always {
                    archiveArtifacts artifacts: 'safety-report.json', allowEmptyArchive: true
                }
            }
        }

        // ── 6. Build Docker Image ──────────────────────────────────────────
        stage('Build Image') {
            steps {
                script {
                    dockerImage = docker.build("${FULL_IMAGE}", "--no-cache .")
                    echo "✅ Built image: ${FULL_IMAGE}"
                }
            }
        }

        // ── 7. Smoke Test (container) ──────────────────────────────────────
        stage('Smoke Test') {
            steps {
                script {
                    dockerImage.withRun("-p ${PORT}:${PORT} -e ENV=test") { container ->
                        sleep(time: 5, unit: 'SECONDS')
                        sh """
                            curl -sf http://localhost:${PORT}/health | python3 -m json.tool
                            curl -sf http://localhost:${PORT}/ready
                            echo "\\n✅ Smoke tests passed"
                        """
                    }
                }
            }
        }

        // ── 8. Push to Registry ────────────────────────────────────────────
        stage('Push Image') {
            when {
                anyOf {
                    branch 'main'
                    branch 'release/*'
                }
            }
            steps {
                script {
                    docker.withRegistry("https://${DOCKER_REGISTRY}", 'DOCKER_REGISTRY_CREDENTIALS') {
                        dockerImage.push(IMAGE_TAG)
                        dockerImage.push('latest')
                        echo "📦 Pushed ${FULL_IMAGE} and ${LATEST_IMAGE}"
                    }
                }
            }
        }

        // ── 9. Deploy to Staging ───────────────────────────────────────────
        stage('Deploy: Staging') {
            when { branch 'main' }
            steps {
                withCredentials([file(credentialsId: 'KUBECONFIG_CREDENTIALS', variable: 'KUBECONFIG')]) {
                    sh """
                        export KUBECONFIG=${KUBECONFIG}
                        kubectl set image deployment/${SERVICE_NAME} \
                            ${SERVICE_NAME}=${FULL_IMAGE} \
                            -n staging \
                            --record
                        kubectl rollout status deployment/${SERVICE_NAME} -n staging --timeout=120s
                        echo "✅ Deployed ${FULL_IMAGE} to staging"
                    """
                }
            }
        }

        // ── 10. Integration Tests (Staging) ───────────────────────────────
        stage('Integration Tests') {
            when { branch 'main' }
            steps {
                sh """
                    . .venv/bin/activate
                    STAGING_URL=https://staging.return-policy.your-domain.com
                    curl -sf \$STAGING_URL/health | python3 -m json.tool
                    curl -sf \$STAGING_URL/api/v1/policy/standard | python3 -m json.tool
                    echo "✅ Integration tests passed"
                """
            }
        }

        // ── 11. Deploy to Production ───────────────────────────────────────
        stage('Deploy: Production') {
            when { branch 'release/*' }
            input {
                message "Deploy ${IMAGE_TAG} to Production?"
                ok "Deploy"
                submitter "tech-lead,devops-team"
            }
            steps {
                withCredentials([file(credentialsId: 'KUBECONFIG_CREDENTIALS', variable: 'KUBECONFIG')]) {
                    sh """
                        export KUBECONFIG=${KUBECONFIG}
                        kubectl set image deployment/${SERVICE_NAME} \
                            ${SERVICE_NAME}=${FULL_IMAGE} \
                            -n production \
                            --record
                        kubectl rollout status deployment/${SERVICE_NAME} -n production --timeout=180s
                        echo "🚀 Deployed ${FULL_IMAGE} to production"
                    """
                }
            }
        }
    }

    // ── Post pipeline ───────────────────────────────────────────────────────
    post {
        always {
            cleanWs()
            echo "Pipeline complete for build #${env.BUILD_NUMBER}"
        }
        success {
            echo "✅ Pipeline succeeded — ${FULL_IMAGE}"
        }
        failure {
            echo "❌ Pipeline FAILED on branch ${env.BRANCH_NAME}"
            // Uncomment to send Slack/email notifications:
            // slackSend channel: '#deployments', color: 'danger',
            //     message: "Build FAILED: ${SERVICE_NAME} #${env.BUILD_NUMBER}"
        }
        unstable {
            echo "⚠️ Pipeline unstable (test failures or coverage below threshold)"
        }
    }
}
