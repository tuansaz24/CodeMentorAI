import pytest

from sandbox import ALL_IMAGES, DockerClient, SandboxError, SandboxRunnerService


@pytest.fixture(scope="session")
def sandbox() -> SandboxRunnerService:
    """Sandbox thật. Máy chưa bật Docker hoặc chưa dựng image thì các test dùng nó được bỏ qua."""
    docker = DockerClient()
    try:
        missing = docker.missing_images(ALL_IMAGES)
    except SandboxError as error:
        pytest.skip(str(error))
    if missing:
        pytest.skip(f"Chưa dựng image {', '.join(missing)}: docker compose --profile sandbox build")
    return SandboxRunnerService(docker_client=docker)
