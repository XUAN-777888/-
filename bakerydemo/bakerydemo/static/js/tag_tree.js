(function() {
    'use strict';

    // 等待页面加载完成
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', initTagTree);
    } else {
        initTagTree();
    }

    function initTagTree() {
        console.log('初始化标签树形结构');

        // 找到标签管理的表格
        const table = document.querySelector('table.listing');
        if (!table) {
            console.log('未找到标签表格');
            return;
        }

        const tbody = table.querySelector('tbody');
        if (!tbody) {
            console.log('未找到表格主体');
            return;
        }

        const rows = tbody.querySelectorAll('tr');
        console.log(`找到 ${rows.length} 行数据`);

        // 为每行添加数据属性
        rows.forEach((row, index) => {
            const nameCell = row.querySelector('.title a');
            if (!nameCell) return;

            const tagName = nameCell.textContent.trim();

            // 尝试从行数据中提取信息
            // 这里需要根据实际页面结构调整
            const cells = row.querySelectorAll('td');
            if (cells.length >= 4) {
                // 假设第一列是名称，第二列是plate，第三列是sort，第四列是状态
                const plate = cells[1].textContent.trim();
                const sort = cells[2].textContent.trim();
                const state = cells[3].textContent.trim();

                // 添加数据属性
                row.setAttribute('data-tag-name', tagName);
                row.setAttribute('data-tag-plate', plate);
                row.setAttribute('data-tag-sort', sort);
                row.setAttribute('data-tag-state', state);
            }

            // 添加缩进和折叠按钮
            addTreeStructure(row, index);
        });

        // 绑定折叠事件
        bindToggleEvents();
    }

    function addTreeStructure(row, index) {
        const nameCell = row.querySelector('.title');
        if (!nameCell) return;

        // 简单的层级判断 - 根据标签名称或索引
        // 这里需要根据您的实际数据结构调整
        let level = 0;
        if (row.getAttribute('data-tag-name').includes('20')) {
            level = 1; // 假设年份是子级
        }

        // 创建新的内容结构
        const originalContent = nameCell.innerHTML;
        const indent = '&nbsp;'.repeat(level * 4);
        const toggleBtn = level === 0 ? '<button class="tree-toggle" data-index="' + index + '">➖</button>' : '<span class="tree-spacer">•</span>';

        nameCell.innerHTML = '<div class="tree-row">' + indent + toggleBtn + ' ' + originalContent + '</div>';

        // 设置行级别
        row.setAttribute('data-tree-level', level);
        if (level > 0) {
            row.classList.add('tree-child');
        }
    }

    function bindToggleEvents() {
        document.addEventListener('click', function(e) {
            if (e.target.classList.contains('tree-toggle')) {
                const index = e.target.getAttribute('data-index');
                toggleChildren(index, e.target);
            }
        });
    }

    function toggleChildren(parentIndex, button) {
        const rows = document.querySelectorAll('table.listing tbody tr');
        const parentRow = rows[parentIndex];
        const parentLevel = parseInt(parentRow.getAttribute('data-tree-level')) || 0;

        let isExpanded = button.textContent === '➖';

        // 切换所有子行的显示
        for (let i = parentIndex + 1; i < rows.length; i++) {
            const row = rows[i];
            const rowLevel = parseInt(row.getAttribute('data-tree-level')) || 0;

            // 如果遇到同级或更高级的行，停止
            if (rowLevel <= parentLevel) break;

            // 切换显示状态
            if (isExpanded) {
                row.style.display = 'none';
            } else {
                row.style.display = '';
            }
        }

        // 更新按钮状态
        button.textContent = isExpanded ? '➕' : '➖';
    }
})();
