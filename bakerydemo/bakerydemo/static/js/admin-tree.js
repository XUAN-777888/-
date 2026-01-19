document.addEventListener('DOMContentLoaded', function() {
    console.log('树形结构脚本加载');

    // 为所有折叠按钮添加事件
    document.addEventListener('click', function(e) {
        if (e.target.classList.contains('toggle-btn')) {
            const tagId = e.target.getAttribute('data-id');
            toggleChildren(tagId, e.target);
        }
    });

    function toggleChildren(parentId, button) {
        // 找到表格中的所有行
        const rows = document.querySelectorAll('#result_list tbody tr');
        let currentIndex = -1;
        let parentLevel = -1;

        // 找到点击的行的索引和级别
        rows.forEach((row, index) => {
            const toggleBtn = row.querySelector('.toggle-btn');
            if (toggleBtn && toggleBtn.getAttribute('data-id') === parentId) {
                currentIndex = index;
                // 估算级别（通过padding计算）
                const paddingDiv = row.querySelector('div[style*="padding-left"]');
                if (paddingDiv) {
                    const padding = parseInt(paddingDiv.style.paddingLeft) || 0;
                    parentLevel = padding / 20;
                }
            }
        });

        if (currentIndex === -1) return;

        // 切换子行的显示
        let shouldHide = button.textContent === '➖';

        for (let i = currentIndex + 1; i < rows.length; i++) {
            const row = rows[i];
            const paddingDiv = row.querySelector('div[style*="padding-left"]');
            if (!paddingDiv) continue;

            const padding = parseInt(paddingDiv.style.paddingLeft) || 0;
            const level = padding / 20;

            // 如果级别小于等于父级级别，说明已经不是子级了
            if (level <= parentLevel) break;

            // 切换显示状态
            if (shouldHide) {
                row.style.display = 'none';
            } else {
                row.style.display = '';
            }
        }

        // 更新按钮图标
        button.textContent = shouldHide ? '➕' : '➖';
    }
});
